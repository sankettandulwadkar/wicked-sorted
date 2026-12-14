"""Translator agent: puts card text into Spanish or Portuguese.

The app's own labels (buttons, headings) are translated once in the app.
This agent handles the sentences that come from the rules pack and the
donation list (reasons, next steps, safety tips, place notes). Each English
sentence is translated once by a small Claude model and saved; after that it
comes straight from the saved list. Numbers, addresses, phone numbers, links
and the names of places and programs are kept exactly as they are. Item names
are translated for display only: the app still sends the English name back.

If Claude can't be reached, the card is shown in English rather than not at
all, and nothing is saved, so the next person gets a fresh try.
"""

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json
import logging
from typing import Any, Callable, cast, Iterable, Optional

import anthropic
from anthropic.types import OutputConfigParam
from pydantic import BaseModel

from wicked_sorted import config
from wicked_sorted.models import Card
from wicked_sorted.models import FoundItem
from wicked_sorted.skills import spend
from wicked_sorted.skills import translations

LOG = logging.getLogger("wicked_sorted.translate")
# Sentences per Claude call. A pile's sentences go out in small batches at the
# same time, so a big pile takes about as long as one card.
BATCH = 12
PARALLEL = 8

PROMPT = """Translate each English sentence below into {language} for a
recycling and donation app used by residents of Massachusetts.

Rules:
- Keep numbers, dates, times, prices, addresses, phone numbers, web links and
  email addresses exactly as written.
- Keep the names of organizations, stores, programs, towns and streets in
  English (for example "Second Chances", "Boston Zero Waste Days", "Somerville").
- Plain, friendly, short. Use the informal "you" ({informal}).
- Safety tips must keep their full meaning; never soften or drop a warning.
- Return exactly one translation per sentence, in the same order.

Sentences (JSON list):
{sentences}"""

INFORMAL = {"es": "tú", "pt": "você"}


class Translated(BaseModel):
    """Claude's answer: one translation per sentence, in order."""

    translations: list[str]


Translate = Callable[[str, list[str]], Optional[list[str]]]


def ask_claude(
    client: anthropic.Anthropic, lang: str, texts: list[str]
) -> Optional[list[str]]:
    """Asks Claude to translate the sentences; None if it couldn't."""
    prompt = PROMPT.format(
        language=translations.LANGUAGES[lang],
        informal=INFORMAL[lang],
        sentences=json.dumps(texts, ensure_ascii=False),
    )
    output_config = cast(OutputConfigParam, {"effort": config.TRANSLATE_EFFORT})
    try:
        response = client.with_options(
            timeout=config.TRANSLATE_TIMEOUT_SECONDS, max_retries=1
        ).messages.parse(
            model=config.TRANSLATE_MODEL,
            max_tokens=16000,
            output_config=output_config,
            output_format=Translated,
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.APIError as error:
        LOG.warning("translation failed: %s", type(error).__name__)
        return None
    spend.record(config.TRANSLATE_MODEL, response)
    parsed: Any = response.parsed_output
    if response.stop_reason != "end_turn" or not isinstance(parsed, Translated):
        return None
    if len(parsed.translations) != len(texts) or not all(
        t.strip() for t in parsed.translations
    ):
        return None
    return [t.strip() for t in parsed.translations]


def translate_texts(
    lang: str, texts: Iterable[str], translate: Optional[Translate]
) -> dict[str, str]:
    """Maps each English sentence to its translation, saved or new.

    Sentences that can't be translated right now are left out, so the caller
    shows them in English.
    """
    wanted = [t for t in dict.fromkeys(texts) if t.strip()]
    if lang not in translations.LANGUAGES or not wanted:
        return {}
    keys = {t: translations.key(lang, t) for t in wanted}
    saved = translations.store().get_many(list(keys.values()))
    result = {t: saved[k] for t, k in keys.items() if k in saved}
    missing = [t for t in wanted if t not in result]
    if missing and translate is not None:
        chunks = [missing[i : i + BATCH] for i in range(0, len(missing), BATCH)]
        with ThreadPoolExecutor(max_workers=min(PARALLEL, len(chunks))) as pool:
            answers = list(pool.map(lambda chunk: translate(lang, chunk), chunks))
        new: dict[str, str] = {}
        for chunk, answer in zip(chunks, answers):
            if answer is not None:
                new.update(zip(chunk, answer))
        if new:
            translations.store().put_many({keys[t]: v for t, v in new.items()})
            result.update(new)
    return result


def _item_names(card: Card) -> list[str]:
    return [card.item, card.matched_as, *card.suggestions]


def _card_texts(card: Card) -> list[str]:
    texts = [card.reason, card.next_step, card.safety_tip, card.question]
    texts += _item_names(card)
    for place in card.places:
        texts += [place.note, place.hours, place.open_status]
    return texts


def translate_cards(
    cards: list[Card], lang: str, translate: Optional[Translate]
) -> list[Card]:
    """Returns the cards with their text in the chosen language.

    Item names go into "names", so taps and reports still send the English
    names the rules know. Place names, addresses and the next-step buttons
    (which the app labels itself) are left as they are.
    """
    if lang not in translations.LANGUAGES:
        return cards
    done = translate_texts(
        lang, (t for card in cards for t in _card_texts(card)), translate
    )

    def tr(text: str) -> str:
        return done.get(text, text)

    return [
        card.model_copy(
            update={
                "names": {n: tr(n) for n in _item_names(card) if n and tr(n) != n},
                "reason": tr(card.reason),
                "next_step": tr(card.next_step),
                "safety_tip": tr(card.safety_tip),
                "question": tr(card.question),
                "places": [
                    p.model_copy(
                        update={
                            "note": tr(p.note),
                            "hours": tr(p.hours),
                            "open_status": tr(p.open_status),
                        }
                    )
                    for p in card.places
                ],
            }
        )
        for card in cards
    ]


def translate_found(
    found: list[FoundItem], lang: str, translate: Optional[Translate]
) -> list[FoundItem]:
    """Adds each photo item's name in the chosen language, for the Confirm screen."""
    done = translate_texts(lang, (f.name for f in found), translate)
    return [f.model_copy(update={"label": done.get(f.name, "")}) for f in found]


@lru_cache(maxsize=1)
def _client() -> anthropic.Anthropic:  # pragma: no cover - needs a Claude key
    return anthropic.Anthropic()


def claude_translator() -> Translate:  # pragma: no cover - needs a Claude key
    """The live translator, sharing one Claude client."""
    return lambda lang, texts: ask_claude(_client(), lang, texts)
