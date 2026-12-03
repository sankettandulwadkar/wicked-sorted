from wicked_sorted.agents.judge import judge
from wicked_sorted.models import Category
from wicked_sorted.models import Condition
from wicked_sorted.models import ItemIn
from wicked_sorted.models import RuleAnswer
from wicked_sorted.models import Stream
from wicked_sorted.skills import rules_pack


def _rules(name, town="somerville"):
    answer = rules_pack.lookup(name, town)
    assert answer is not None
    return answer


def test_recycle_names_town_bin():
    card = judge(ItemIn(name="soda can"), _rules("soda can"), donation_accepted=False)
    assert card.verdict == Stream.RECYCLE
    assert "Zero-Sort" in card.next_step
    assert card.rule_ids == ["ma.recycle.aluminum_can"]
    assert "bans it from the trash" in card.reason


def test_usable_donatable_item_is_donated():
    item = ItemIn(name="jacket", condition=Condition.WORN)
    card = judge(item, _rules("jacket"), donation_accepted=True)
    assert card.verdict == Stream.DONATE
    assert card.question == ""


def test_broken_textiles_go_to_dropoff_not_trash():
    item = ItemIn(name="torn shirt", condition=Condition.BROKEN)
    card = judge(item, _rules("shirt"), donation_accepted=True)
    assert card.verdict == Stream.SPECIAL_DROPOFF


def test_unknown_condition_asks_question():
    card = judge(ItemIn(name="laptop"), _rules("laptop"), donation_accepted=True)
    assert card.verdict == Stream.SPECIAL_DROPOFF
    assert card.question == "Does it still work?"


def test_hazardous_item_carries_safety_tip():
    card = judge(
        ItemIn(name="phone battery"), _rules("phone battery"), donation_accepted=False
    )
    assert card.verdict == Stream.SPECIAL_DROPOFF
    assert "Tape" in card.safety_tip
    assert "hazardous" in card.reason


def test_bulky_item_mentions_pickup():
    card = judge(ItemIn(name="mattress"), _rules("mattress"), donation_accepted=False)
    assert "bulky-item pickup" in card.next_step


def test_trash_allowed_item():
    card = judge(ItemIn(name="chip bag"), _rules("chip bag"), donation_accepted=False)
    assert card.verdict == Stream.TRASH


def test_hard_rule_blocks_bad_trash_rule():
    bad = RuleAnswer(
        category=Category(
            rule_id="x.bad", names=["thing"], stream=Stream.TRASH, hazardous=True
        ),
        town_covered=True,
        last_updated="2026-12-01",
        town_link="https://example.org",
    )
    card = judge(ItemIn(name="thing"), bad, donation_accepted=False)
    assert card.verdict == Stream.NOT_SURE
    assert card.link == "https://example.org"


def test_no_rule_is_not_sure():
    card = judge(ItemIn(name="garden gnome"), None, donation_accepted=False)
    assert card.verdict == Stream.NOT_SURE
    assert card.rule_ids == []


def test_uncovered_town_adds_note():
    rules = _rules("cardboard", town="worcester")
    card = judge(ItemIn(name="cardboard"), rules, donation_accepted=False)
    assert "aren't covered yet" in card.reason
    assert "your curbside recycling" in card.next_step


def test_sell_added_at_or_above_cutoff():
    item = ItemIn(name="laptop", condition=Condition.WORKS)
    rules = _rules("laptop")
    assert judge(item, rules, True, price_low=20.0).sell
    assert not judge(item, rules, True, price_low=19.99).sell
    assert not judge(item, rules, True).sell
    broken = ItemIn(name="laptop", condition=Condition.BROKEN)
    assert not judge(broken, rules, True, price_low=200.0).sell
