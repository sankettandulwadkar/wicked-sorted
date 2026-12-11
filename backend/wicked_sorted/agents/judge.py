"""Judge agent: picks the verdict for one item.

The order follows the spec: hard rules in code first, then Donate, then
Recycle or Special drop-off, then Trash only when allowed. Sell is added as a
quiet secondary option for usable items that groups would also take, with
search links and a listing to copy; there is no price estimate. This module
is the code half of the Judge; the model check is added once the Vision agent
lands.
"""

from typing import Optional

from wicked_sorted.models import Card
from wicked_sorted.models import Condition
from wicked_sorted.models import ItemIn
from wicked_sorted.models import Place
from wicked_sorted.models import RuleAnswer
from wicked_sorted.models import Stream
from wicked_sorted.skills.hazard_check import trash_forbidden
from wicked_sorted.skills.rules_pack import statewide_dropoff_link

NOT_COVERED_NOTE = " Local details for your town aren't covered yet."


TEXTILES = "ma.dropoff.textiles"


def _usable(item: ItemIn) -> bool:
    return item.condition in (Condition.WORKS, Condition.WORN)


def _condition_question(item: ItemIn, category_id: str) -> str:
    if category_id == TEXTILES:
        return f"Is the {item.name} still in good shape?"
    return f"Does the {item.name} still work?"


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
    # A network of bins is named once, as "the closest textile drop-off bin".
    names = list(
        dict.fromkeys(
            p.name if p.live_hours else f"the closest {p.name[0].lower()}{p.name[1:]}"
            for p in places
        )
    )
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " or " + names[-1]


def _join(*parts: str) -> str:
    return " ".join(p for p in parts if p)


def _dropoff_step(rules: RuleAnswer, sites: list[Place]) -> str:
    category = rules.category
    if category.bulky:
        instruction = rules.bulky_instruction or (
            "Book your town's bulky-item pickup; your town's page has the details."
        )
        return _join(instruction, category.prep)
    if sites:
        return _join(f"Take it to {_join_names(sites)}.", category.prep)
    if category.instruction:
        return _join(category.instruction, category.prep)
    return _join(
        "Take it to a special drop-off site; MassDEP's Beyond the Bin lists them.",
        category.prep,
    )


def _next_step(
    item: ItemIn, verdict: Stream, rules: RuleAnswer, places: list[Place]
) -> str:
    category = rules.category
    if verdict == Stream.DONATE:
        return f"Donate it to {_join_names(places)}."
    if verdict == Stream.RECYCLE:
        instruction = (
            rules.recycle_instruction or "Put it in your curbside recycling bin."
        )
        if item.clean is False and category.greasy_prep:
            return _join(category.greasy_prep, instruction)
        return _join(instruction, category.prep)
    if verdict == Stream.SPECIAL_DROPOFF:
        return _dropoff_step(rules, places)
    trash_step = category.instruction or "Put it in the trash."
    return _join(trash_step, category.prep, rules.trash_rule)


def _places(verdict: Stream, orgs: list[Place], sites: list[Place]) -> list[Place]:
    if verdict == Stream.DONATE:
        return orgs
    return sites if verdict == Stream.SPECIAL_DROPOFF else []


def _link(verdict: Stream, rules: RuleAnswer, sites: list[Place]) -> str:
    needs_directory = verdict == Stream.SPECIAL_DROPOFF and not sites
    if needs_directory and not rules.category.bulky:
        return statewide_dropoff_link()
    return rules.town_link


def _reason(verdict: Stream, rules: RuleAnswer) -> str:
    category = rules.category
    reasons = {
        Stream.DONATE: "It still has use, and local groups accept it.",
        Stream.RECYCLE: "Massachusetts recycling accepts it.",
        Stream.SPECIAL_DROPOFF: "It doesn't belong in regular recycling.",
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
    *,
    dropoff_sites: Optional[list[Place]] = None,
) -> Card:
    """Returns the result card for one item."""
    if rules is None:
        return _not_sure(item, rules)
    verdict = _stream_for(item, rules, donation_orgs)
    if verdict == Stream.NOT_SURE:
        return _not_sure(item, rules)
    category = rules.category
    sites = dropoff_sites or []
    places = _places(verdict, donation_orgs, sites)
    needs_condition = category.donatable and item.condition is None
    return Card(
        item=item.name,
        verdict=verdict,
        reason=_reason(verdict, rules),
        next_step=_next_step(item, verdict, rules, places),
        rule_ids=[category.rule_id],
        safety_tip=category.safety_tip,
        question=(
            _condition_question(item, category.rule_id) if needs_condition else ""
        ),
        places=places,
        sell=_usable(item) and category.donatable,
        condition=item.condition,
        last_updated=rules.last_updated,
        link=_link(verdict, rules, sites),
    )
