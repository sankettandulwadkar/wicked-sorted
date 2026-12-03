"""Item matcher agent: maps a typed word to an item the rules pack knows.

Runs only when the plain name lookup finds nothing (for example "hoodie" or
"glass"). It never writes rules: it can only pick a name that is already in
the rules pack, or suggest a few more specific names for the user to tap.
"""

from functools import lru_cache
from typing import Any, Callable, cast, Optional

import anthropic
from anthropic.types import OutputConfigParam
from pydantic import BaseModel
from pydantic import Field

from wicked_sorted import config
from wicked_sorted.skills import rules_pack

MAX_SUGGESTIONS = 3

PROMPT = """You match what a Massachusetts resident typed to an item in a
recycling guide. Known item names:
{names}

They typed: "{text}"

If one known name clearly means the same kind of item, return it as "match"
(for example "hoodie" -> "clothes", "pickle jar" -> "glass jar"). Copy the
name exactly from the list.
If what they typed could mean items that are handled differently (for example
"glass" could be a jar, a drinking glass or a window), return no match and give
up to three known names they might mean as "suggestions", most likely first.
If nothing fits, return no match and no suggestions. Never invent a name."""


class Match(BaseModel):
    """The matcher's answer for one typed item."""

    match: Optional[str] = Field(default=None, description="A known item name")
    suggestions: list[str] = Field(default_factory=list)


Matcher = Callable[[str], Match]


def _known_names() -> list[str]:
    categories = rules_pack.load_state_pack()["categories"].values()
    return sorted({name for c in categories for name in c["names"]})


def _clean(answer: Match) -> Match:
    """Keeps only names that really are in the rules pack."""
    known = set(_known_names())
    match = answer.match if answer.match in known else None
    suggestions = [s for s in answer.suggestions if s in known and s != match]
    return Match(match=match, suggestions=suggestions[:MAX_SUGGESTIONS])


def match_item(client: anthropic.Anthropic, text: str) -> Match:
    """Asks Claude which known item the typed text means; empty Match on failure."""
    prompt = PROMPT.format(names=", ".join(_known_names()), text=text[:120])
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
    parsed: Any = response.parsed_output
    if response.stop_reason != "end_turn" or not isinstance(parsed, Match):
        return Match()
    return _clean(parsed)


def cached_matcher(client: anthropic.Anthropic) -> Matcher:
    """Returns a matcher that remembers answers, since people type the same words."""

    @lru_cache(maxsize=512)
    def matcher(text: str) -> Match:
        return match_item(client, rules_pack.normalize(text) or text)

    return matcher
