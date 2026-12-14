"""Item matcher agent: maps a typed word to an item the rules pack knows.

Runs only when the plain name lookup finds nothing (for example "hoodie" or
"wireless mouse"). Claude decides which category the item belongs to, from a
short description of each, so items we never listed still match. It never
writes rules: it can only pick a name that is already in the rules pack, or
suggest a few more specific names for the user to tap.

It learns from people: a match that enough people confirmed comes straight
from match memory, and people's votes raise or lower Claude's confidence.
"""

from functools import lru_cache
import json
import logging
from typing import Any, Callable, cast, Optional

import anthropic
from anthropic.types import OutputConfigParam
from pydantic import BaseModel
from pydantic import Field

from wicked_sorted import config
from wicked_sorted.skills import match_memory
from wicked_sorted.skills import rules_pack
from wicked_sorted.skills import spend

MAX_SUGGESTIONS = 3
# Below this, a match is offered as a choice instead of being used.
MIN_CONFIDENCE = 0.5

PROMPT = """You match what a Massachusetts resident typed to an item in a
recycling guide. The guide's categories, each with what belongs in it and the
item names it knows:
{categories}

They typed: "{text}"

Decide which category the item belongs to, even if its name isn't listed (for
example a wireless mouse, a charging cable or a smartwatch are electronics).
Return as "match" the listed name in that category that is the same item, or
else the category's most general listed name (for example "hoodie" ->
"clothes", "pickle jar" -> "glass jar", "wireless mouse" -> "electronics").
Copy the name exactly from the list. Set "confidence" from 0 to 1 for how sure
you are that the item belongs in that category.
Also give up to three other known names they might have meant as
"suggestions", most likely first, in case the match is wrong; this also helps
with typos.
If what they typed could mean items that are handled differently (for example
"glass" could be a jar, a drinking glass or a window), return no match and put
the likely names in "suggestions". If no category fits, return no match and no
suggestions. Never invent a name."""


class Match(BaseModel):
    """The matcher's answer for one typed item."""

    match: Optional[str] = Field(default=None, description="A known item name")
    confidence: float = Field(default=0.0, ge=0, le=1)
    suggestions: list[str] = Field(default_factory=list)
    learned: bool = Field(default=False, description="True when people taught it")


Matcher = Callable[[str], Match]


def _categories_text() -> str:
    """One line per category: what belongs in it, then its names."""
    lines = []
    for category in rules_pack.load_state_pack()["categories"].values():
        kind = category.get("kind", "")
        lines.append(f"- {kind} Names: {', '.join(category['names'])}")
    return "\n".join(lines)


def _known_names() -> list[str]:
    categories = rules_pack.load_state_pack()["categories"].values()
    return sorted({name for c in categories for name in c["names"]})


def _clean(answer: Match) -> Match:
    """Keeps only names that really are in the rules pack."""
    known = set(_known_names())
    match = answer.match if answer.match in known else None
    suggestions = [s for s in answer.suggestions if s in known and s != match]
    return Match(
        match=match,
        confidence=answer.confidence if match else 0.0,
        suggestions=suggestions[:MAX_SUGGESTIONS],
    )


def match_item(client: anthropic.Anthropic, text: str) -> Match:
    """Asks Claude which known item the typed text means; empty Match on failure."""
    prompt = PROMPT.format(categories=_categories_text(), text=text[:120])
    output_config = cast(OutputConfigParam, {"effort": config.MATCH_EFFORT})
    try:
        response = client.with_options(
            timeout=config.MATCH_TIMEOUT_SECONDS, max_retries=1
        ).messages.parse(
            model=config.MATCH_MODEL,
            max_tokens=2000,
            output_config=output_config,
            output_format=Match,
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.APIError:
        return Match()
    spend.record(config.MATCH_MODEL, response)
    parsed: Any = response.parsed_output
    if response.stop_reason != "end_turn" or not isinstance(parsed, Match):
        return Match()
    return _clean(parsed)


def blend(text: str, answer: Match) -> Match:
    """Mixes Claude's confidence with people's votes; weak matches become choices."""
    if answer.match is None:
        return answer
    match_memory.remember_ai(text, answer.match, answer.confidence)
    learned = match_memory.learned_confidence(text, answer.match)
    confidence = answer.confidence if learned is None else learned
    if confidence < MIN_CONFIDENCE:
        choices = [answer.match] + answer.suggestions
        return Match(suggestions=choices[:MAX_SUGGESTIONS])
    return answer.model_copy(update={"confidence": round(confidence, 2)})


def _from_memory(text: str) -> Optional[Match]:
    trusted = match_memory.trusted(text)
    if trusted is None:
        return None
    others = [
        v.name
        for v in match_memory.store().votes(match_memory.key(text))
        if v.name != trusted.name and v.yes > 0
    ]
    return Match(
        match=trusted.name,
        confidence=round(trusted.confidence, 2),
        suggestions=others[:MAX_SUGGESTIONS],
        learned=True,
    )


def cached_matcher(client: anthropic.Anthropic) -> Matcher:
    """Returns a matcher that checks what people taught it before asking Claude."""

    @lru_cache(maxsize=512)
    def ask_claude(text: str) -> Match:
        return match_item(client, text)

    def matcher(text: str) -> Match:
        learned = _from_memory(text)
        if learned:
            return learned
        return blend(text, ask_claude(match_memory.key(text) or text))

    return matcher


MATCH_LOG = logging.getLogger("wicked_sorted.match")
MATCH_LOG.setLevel(logging.INFO)


def log_match(text: str, found: Match) -> None:
    """Logs one match as a JSON line, so we can track whether matching improves.

    Confidence is for us, not the user. Only the typed words are logged.
    """
    MATCH_LOG.info(
        json.dumps(
            {
                "event": "match",
                "text": match_memory.key(text) or text,
                "match": found.match,
                "confidence": found.confidence,
                "learned": found.learned,
                "suggestions": found.suggestions,
            }
        )
    )


def log_missing(text: str) -> None:
    """Logs an item someone confirmed but we have no rule for, as a JSON line."""
    MATCH_LOG.info(
        json.dumps({"event": "missing_rule", "text": match_memory.key(text) or text})
    )
