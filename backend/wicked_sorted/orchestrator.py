"""Orchestrator: runs the per-scan agents and builds the cards.

Agents never call each other; this module passes results between them.
"""

import asyncio

import anthropic

from wicked_sorted import config
from wicked_sorted.agents.judge import judge
from wicked_sorted.agents.vision import identify_items
from wicked_sorted.agents.vision import VisionError
from wicked_sorted.agents.vision import VisionItem
from wicked_sorted.models import Card
from wicked_sorted.models import ItemIn
from wicked_sorted.skills import donation_list
from wicked_sorted.skills import dropoff_finder
from wicked_sorted.skills import rules_pack


def sort_items(items: list[ItemIn], town: str, sell_cutoff: float) -> list[Card]:
    """Returns one card per named item."""
    cards = []
    for item in items:
        rules = rules_pack.lookup(item.name, town)
        orgs, sites = [], []
        if rules and rules.category.donatable:
            orgs = donation_list.orgs_for(rules.category.rule_id, town)
        if rules:
            sites = dropoff_finder.sites_for(rules.category.rule_id, town)
        cards.append(
            judge(item, rules, orgs, dropoff_sites=sites, sell_cutoff=sell_cutoff)
        )
    return cards


def _to_item(found: VisionItem) -> ItemIn:
    name = found.name if found.count == 1 else f"{found.name} (x{found.count})"
    return ItemIn(name=name[:120], condition=found.condition)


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
    try:
        found = await asyncio.wait_for(
            identify_items(client, photo, media_type),
            timeout=config.VISION_TIMEOUT_SECONDS,
        )
    except asyncio.TimeoutError as error:
        raise VisionError("Vision timed out.") from error
    except anthropic.APIError as error:
        raise VisionError(f"Vision call failed: {type(error).__name__}") from error
    return sort_items([_to_item(f) for f in found], town, sell_cutoff)
