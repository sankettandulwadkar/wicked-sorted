"""Judge agent: picks the verdict for one item.

The order follows the spec: hard rules in code first, then Donate, then
Recycle or Special drop-off, then Trash only when allowed. Sell is added as a
secondary option. This module is the code half of the Judge; the model check
is added once the Vision agent lands.
"""

from typing import Optional

from wicked_sorted.models import Card
from wicked_sorted.models import Condition
from wicked_sorted.models import ItemIn
from wicked_sorted.models import Place
from wicked_sorted.models import RuleAnswer
from wicked_sorted.models import Stream
from wicked_sorted.skills.hazard_check import trash_forbidden

DEFAULT_SELL_CUTOFF = 20.0
NOT_COVERED_NOTE = " Local details for your town aren't covered yet."


def _usable(item: ItemIn) -> bool:
    return item.condition in (Condition.WORKS, Condition.WORN)


def _not_sure(item: ItemIn, rules: Optional[RuleAnswer]) -> Card:
    return Card(
        item=item.name,
        verdict=Stream.NOT_SURE,
        reason="We don't have a rule for this item yet.",
        next_step="Check your town's recycling page.",
        last_updated=rules.last_updated if rules else "",
        link=rules.town_link if rules else "",
    )


def _stream_for(item: ItemIn, rules: RuleAnswer, orgs: list[Place]) -> Stream:
    category = rules.category
    if category.donatable and orgs and _usable(item):
        return Stream.DONATE
    if category.stream == Stream.TRASH and trash_forbidden(category):
        return Stream.NOT_SURE
    return category.stream


def _join_names(places: list[Place]) -> str:
    names = [p.name for p in places]
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " or " + names[-1]


def _next_step(verdict: Stream, rules: RuleAnswer, orgs: list[Place]) -> str:
    category = rules.category
    if verdict == Stream.DONATE:
        return f"Donate it to {_join_names(orgs)}."
    if verdict == Stream.RECYCLE:
        bin_name = rules.recycling_bin or "curbside recycling bin"
        return f"Put it in your {bin_name}. {category.prep}".strip()
    if verdict == Stream.SPECIAL_DROPOFF:
        where = "Book a bulky-item pickup or take it" if category.bulky else "Take it"
        return f"{where} to a special drop-off site. {category.prep}".strip()
    return f"Put it in the trash. {category.prep}".strip()


def _reason(verdict: Stream, rules: RuleAnswer) -> str:
    category = rules.category
    reasons = {
        Stream.DONATE: "It still has use, and local groups accept it.",
        Stream.RECYCLE: "Massachusetts curbside recycling accepts it.",
        Stream.SPECIAL_DROPOFF: "It doesn't belong in the curbside cart.",
        Stream.TRASH: "It can't be recycled or donated here.",
    }
    reason = reasons[verdict]
    if category.trash_banned:
        reason += " Massachusetts bans it from the trash."
    elif category.hazardous:
        reason += " It's hazardous, so it never goes in the trash."
    if not rules.town_covered:
        reason += NOT_COVERED_NOTE
    return reason


def judge(
    item: ItemIn,
    rules: Optional[RuleAnswer],
    donation_orgs: list[Place],
    price_low: Optional[float] = None,
    sell_cutoff: float = DEFAULT_SELL_CUTOFF,
) -> Card:
    """Returns the result card for one item."""
    if rules is None:
        return _not_sure(item, rules)
    verdict = _stream_for(item, rules, donation_orgs)
    if verdict == Stream.NOT_SURE:
        return _not_sure(item, rules)
    category = rules.category
    needs_condition = category.donatable and item.condition is None
    return Card(
        item=item.name,
        verdict=verdict,
        reason=_reason(verdict, rules),
        next_step=_next_step(verdict, rules, donation_orgs),
        rule_ids=[category.rule_id],
        safety_tip=category.safety_tip,
        question="Does it still work?" if needs_condition else "",
        places=donation_orgs if verdict == Stream.DONATE else [],
        sell=_usable(item) and price_low is not None and price_low >= sell_cutoff,
        last_updated=rules.last_updated,
        link=rules.town_link,
    )
