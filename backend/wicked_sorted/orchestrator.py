"""Orchestrator: runs the per-scan agents and builds the cards.

Agents never call each other; this module passes results between them.
"""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

import anthropic

from wicked_sorted import config
from wicked_sorted.agents.item_matcher import log_match
from wicked_sorted.agents.item_matcher import Match
from wicked_sorted.agents.item_matcher import Matcher
from wicked_sorted.agents.judge import judge
from wicked_sorted.agents.vision import identify_items
from wicked_sorted.agents.vision import VisionError
from wicked_sorted.agents.vision import VisionItem
from wicked_sorted.models import Card
from wicked_sorted.models import FoundItem
from wicked_sorted.models import ItemIn
from wicked_sorted.models import RuleAnswer
from wicked_sorted.skills import donation_list
from wicked_sorted.skills import dropoff_finder
from wicked_sorted.skills import place_hours
from wicked_sorted.skills import rules_pack

# Item matcher calls made at once for one pile (a pile has at most 20 items).
MATCH_WORKERS = 8


def _rules_for(
    item: ItemIn, town: str, matcher: Optional[Matcher]
) -> tuple[Optional[RuleAnswer], Optional[Match]]:
    """Looks the item up by name, then asks the matcher if the name is unknown."""
    rules = rules_pack.lookup(item.name, town)
    if matcher is None:
        return rules, None
    if rules:
        if not rules_pack.is_loose_match(item.name):
            return rules, None
        # Only a general word matched; keep it unless the matcher knows better.
        found = matcher(item.name)
        better = rules_pack.lookup(found.match, town) if found.match else None
        return (better, found) if better else (rules, None)
    found = matcher(item.name)
    if found.match:
        return rules_pack.lookup(found.match, town), found
    return None, found


def _explain_match(card: Card, found: Optional[Match]) -> None:
    """Tells the user how a typed word was read, so they can correct it."""
    if found is None:
        return
    log_match(card.item, found)
    card.suggestions = found.suggestions
    if found.match:
        card.matched_as = found.match
        card.match_confidence = found.confidence
        card.match_learned = found.learned
    elif found.suggestions:
        card.reason = "We're not sure which item you mean."
        card.next_step = "Tap the one you mean, or type it a different way."


def sort_items(
    items: list[ItemIn],
    town: str,
    sell_cutoff: float,
    matcher: Optional[Matcher] = None,
) -> list[Card]:
    """Returns one card per named item.

    Unknown names each need a call to the item matcher, so they're looked up at
    the same time; a big pile takes about as long as its slowest item.
    """
    with ThreadPoolExecutor(max_workers=MATCH_WORKERS) as pool:
        looked_up = list(pool.map(lambda item: _rules_for(item, town, matcher), items))
    cards = []
    for item, (rules, found) in zip(items, looked_up):
        orgs, sites = [], []
        if rules and rules.category.donatable:
            orgs = donation_list.orgs_for(rules.category.rule_id, town)
        if rules:
            sites = dropoff_finder.sites_for(rules.category.rule_id, town)
        card = judge(item, rules, orgs, dropoff_sites=sites, sell_cutoff=sell_cutoff)
        _explain_match(card, found)
        cards.append(card)
    return place_hours.add_live_hours(cards)


def _to_item(found: VisionItem) -> ItemIn:
    name = found.name if found.count == 1 else f"{found.name} (x{found.count})"
    return ItemIn(name=name[:120], condition=found.condition)


def _to_found(found: VisionItem) -> FoundItem:
    item = _to_item(found)
    category = rules_pack.find_category(item.name)
    return FoundItem(
        name=item.name,
        condition=item.condition,
        food_packaging=category is not None and bool(category.greasy_prep),
    )


async def _vision(
    client: anthropic.AsyncAnthropic, photo: bytes, media_type: str
) -> list[VisionItem]:
    try:
        return await asyncio.wait_for(
            identify_items(client, photo, media_type),
            timeout=config.VISION_TIMEOUT_SECONDS,
        )
    except asyncio.TimeoutError as error:
        raise VisionError("Vision timed out.") from error
    except anthropic.APIError as error:
        raise VisionError(f"Vision call failed: {type(error).__name__}") from error


async def identify_photo(
    client: anthropic.AsyncAnthropic, photo: bytes, media_type: str
) -> list[FoundItem]:
    """Names the items in a photo for the Confirm items screen.

    Raises:
        VisionError: the photo couldn't be read; the user should retake it.
    """
    return [_to_found(f) for f in await _vision(client, photo, media_type)]


async def sort_photo(
    client: anthropic.AsyncAnthropic,
    photo: bytes,
    media_type: str,
    town: str,
    sell_cutoff: float,
) -> list[Card]:
    """Names the items in a photo, then returns one card per item.

    Raises:
        VisionError: the photo couldn't be read; only this failure stops a scan.
    """
    found = await _vision(client, photo, media_type)
    return sort_items([_to_item(f) for f in found], town, sell_cutoff)
