"""Town rules lookup: reads the versioned MA rules pack and town overlays."""

from functools import lru_cache
import json
from pathlib import Path
import re
from typing import Any, Optional

from wicked_sorted.models import Category
from wicked_sorted.models import RuleAnswer

RULES_DIR = Path(__file__).resolve().parents[2] / "rules" / "ma"
_QUESTION_WORDS = re.compile(
    r"^(can|do|does|should|how|where|what)\b.*?\b(recycle|donate|trash|toss|"
    r"throw out|throw away|get rid of|do with)\b",
)


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data: dict[str, Any] = json.load(handle)
    return data


@lru_cache(maxsize=1)
def load_state_pack() -> dict[str, Any]:
    """Returns the statewide pack."""
    return _read_json(RULES_DIR / "state.json")


@lru_cache(maxsize=16)
def load_town_overlay(town: str) -> Optional[dict[str, Any]]:
    """Returns the overlay for a pilot town, or None if the town isn't covered."""
    slug = town.strip().lower().replace(" ", "_")
    if not re.fullmatch(r"[a-z_]+", slug):
        return None
    path = RULES_DIR / "towns" / f"{slug}.json"
    return _read_json(path) if path.exists() else None


def normalize(text: str) -> str:
    """Lowercases an item name or typed question and strips filler words."""
    cleaned = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = _QUESTION_WORDS.sub("", cleaned).strip()
    return re.sub(r"^(a|an|the|my|this|these|old) ", "", cleaned)


def _matches(text: str, name: str) -> bool:
    return re.search(rf"\b{re.escape(name)}s?\b", text) is not None


def find_category(text: str) -> Optional[Category]:
    """Finds the category whose name matches the text best (longest match wins)."""
    query = normalize(text)
    best: Optional[Category] = None
    best_len = 0
    for raw in load_state_pack()["categories"].values():
        for name in raw["names"]:
            if len(name) > best_len and _matches(query, name):
                best, best_len = Category(**raw), len(name)
    return best


def is_loose_match(text: str) -> bool:
    """True when only one general word of a longer name matched.

    "la croix can" matches "can" (a food can) and "box tv" matches "box"
    (cardboard); the item matcher should get a say before we trust those.
    """
    category = find_category(text)
    if category is None:
        return False
    query = normalize(text)
    best = max((n for n in category.names if _matches(query, n)), key=len)
    return " " not in best and query not in (best, f"{best}s")


def lookup(item_name: str, town: str) -> Optional[RuleAnswer]:
    """Returns the rules for an item in a town, or None if no rule applies."""
    category = find_category(item_name)
    if category is None:
        return None
    state = load_state_pack()
    overlay = load_town_overlay(town)
    if overlay is None:
        return RuleAnswer(
            category=category,
            town_covered=False,
            last_updated=state["last_updated"],
        )
    override = overlay.get("overrides", {}).get(category.rule_id, {})
    if override:
        category = category.model_copy(update=override)
    bulky = overlay.get("bulky", {})
    return RuleAnswer(
        category=category,
        town_covered=True,
        last_updated=overlay["last_updated"],
        recycling_bin=overlay.get("recycling_bin", ""),
        recycle_instruction=overlay.get("recycle_instruction", ""),
        trash_rule=overlay.get("trash_rule", ""),
        bulky_instruction=(
            bulky.get(category.rule_id, bulky.get("default", ""))
            if category.bulky
            else ""
        ),
        town_link=overlay.get("links", {}).get("town", ""),
    )


def town_source(town: str) -> tuple[str, str, str]:
    """Returns the town's name, its rules page and when its rules were checked.

    A town we don't cover gets the statewide date and no page.
    """
    overlay = load_town_overlay(town)
    if overlay is None:
        return "", "", str(load_state_pack()["last_updated"])
    return (
        str(overlay["name"]),
        overlay.get("links", {}).get("town", ""),
        str(overlay["last_updated"]),
    )


def statewide_dropoff_link() -> str:
    """Returns MassDEP's Beyond the Bin directory, used when a town has no site."""
    link: str = load_state_pack()["sources"]["ma.src.beyond_the_bin"]
    return link
