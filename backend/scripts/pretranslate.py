"""Translates the common card sentences ahead of time, so nobody waits for them.

Builds a card for every known item in every pilot town (and each condition
for things that can be donated), then has Claude translate any sentence that
isn't saved yet into Spanish and Portuguese. Saved sentences are skipped, so
running it again only translates what's new or changed.

Run with the wicked-sorted AWS profile:
    AWS_PROFILE=wicked-sorted python scripts/pretranslate.py dev
"""

import os
from pathlib import Path
import sys

import boto3  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# pylint: disable=wrong-import-position
from wicked_sorted import orchestrator  # noqa: E402
from wicked_sorted import secrets  # noqa: E402
from wicked_sorted.agents import translator  # noqa: E402
from wicked_sorted.agents.judge import DEFAULT_SELL_CUTOFF  # noqa: E402
from wicked_sorted.models import Condition  # noqa: E402
from wicked_sorted.models import ItemIn  # noqa: E402
from wicked_sorted.skills import rules_pack  # noqa: E402
from wicked_sorted.skills import translations  # noqa: E402


def _api_env(stage: str) -> dict[str, str]:
    functions = boto3.client("lambda", region_name="us-east-1").list_functions()
    for function in functions["Functions"]:
        if function["FunctionName"].startswith(f"WickedSorted-{stage}-ApiFunction"):
            return dict(function["Environment"]["Variables"])
    raise SystemExit(f"No WickedSorted-{stage} API function found.")


def common_sentences() -> list[str]:
    """Every sentence a card can show for a known item in a pilot town."""
    towns = sorted(p.stem for p in (rules_pack.RULES_DIR / "towns").glob("*.json"))
    items = []
    for raw in rules_pack.load_state_pack()["categories"].values():
        name = raw["names"][0]
        items.append(ItemIn(name=name))
        if raw.get("donatable"):
            items += [ItemIn(name=name, condition=c) for c in Condition]
    sentences: list[str] = []
    for town in towns:
        for card in orchestrator.sort_items(items, town, DEFAULT_SELL_CUTOFF, None):
            sentences += [card.item, card.reason, card.next_step]
            sentences += [card.safety_tip, card.question]
            for place in card.places:
                sentences += [place.note, place.action_label]
    return [s for s in dict.fromkeys(sentences) if s.strip()]


def main(stage: str) -> None:
    """Translates and saves every common sentence that isn't saved yet."""
    env = _api_env(stage)
    os.environ[translations.TABLE_VAR] = env[translations.TABLE_VAR]
    os.environ[secrets.SECRET_ID_VAR] = env[secrets.SECRET_ID_VAR]
    os.environ[secrets.SECRET_REGION_VAR] = env[secrets.SECRET_REGION_VAR]
    secrets.load_keys()
    os.environ.pop("GOOGLE_MAPS_API_KEY", None)  # no live hours needed here
    sentences = common_sentences()
    translate = translator.claude_translator()
    for lang in translations.LANGUAGES:
        done = translator.translate_texts(lang, sentences, translate)
        print(f"{lang}: {len(done)} of {len(sentences)} sentences saved")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
