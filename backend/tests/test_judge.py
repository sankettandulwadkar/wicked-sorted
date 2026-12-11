from wicked_sorted import orchestrator
from wicked_sorted.agents.judge import judge
from wicked_sorted.models import Category
from wicked_sorted.models import Condition
from wicked_sorted.models import ItemIn
from wicked_sorted.models import Place
from wicked_sorted.models import RuleAnswer
from wicked_sorted.models import Stream
from wicked_sorted.skills import rules_pack

ORGS = [Place(name="Second Chances"), Place(name="Sister Thrift")]


def _rules(name, town="somerville"):
    answer = rules_pack.lookup(name, town)
    assert answer is not None
    return answer


def test_recycle_names_town_bin():
    card = judge(ItemIn(name="soda can"), _rules("soda can"), donation_orgs=[])
    assert card.verdict == Stream.RECYCLE
    assert card.next_step.startswith("Put it in your Zero-Sort recycling cart.")
    assert card.rule_ids == ["ma.recycle.aluminum_can"]
    assert "bans it from the trash" in card.reason


def test_usable_donatable_item_is_donated():
    item = ItemIn(name="jacket", condition=Condition.WORN)
    card = judge(item, _rules("jacket"), donation_orgs=ORGS)
    assert card.verdict == Stream.DONATE
    assert card.question == ""
    assert card.next_step == "Donate it to Second Chances or Sister Thrift."
    assert [p.name for p in card.places] == ["Second Chances", "Sister Thrift"]


def test_single_org_named():
    item = ItemIn(name="jacket", condition=Condition.WORKS)
    card = judge(item, _rules("jacket"), donation_orgs=ORGS[:1])
    assert card.next_step == "Donate it to Second Chances."


def test_usable_item_without_orgs_is_not_donated():
    item = ItemIn(name="jacket", condition=Condition.WORKS)
    card = judge(item, _rules("jacket"), donation_orgs=[])
    assert card.verdict == Stream.SPECIAL_DROPOFF
    assert card.places == []


def test_broken_textiles_go_to_dropoff_not_trash():
    item = ItemIn(name="torn shirt", condition=Condition.BROKEN)
    card = judge(item, _rules("shirt"), donation_orgs=ORGS)
    assert card.verdict == Stream.SPECIAL_DROPOFF


def test_unknown_condition_asks_question():
    card = judge(ItemIn(name="laptop"), _rules("laptop"), donation_orgs=ORGS)
    assert card.verdict == Stream.SPECIAL_DROPOFF
    assert card.question == "Does the laptop still work?"


def test_textiles_question_asks_about_shape():
    card = judge(ItemIn(name="towel"), _rules("towel"), donation_orgs=ORGS)
    assert card.question == "Is the towel still in good shape?"


def test_hazardous_item_carries_safety_tip():
    card = judge(
        ItemIn(name="phone battery"), _rules("phone battery"), donation_orgs=[]
    )
    assert card.verdict == Stream.SPECIAL_DROPOFF
    assert "Tape" in card.safety_tip
    assert "hazardous" in card.reason


def test_bulky_item_mentions_pickup():
    card = judge(ItemIn(name="mattress"), _rules("mattress"), donation_orgs=[])
    assert "bulky-item pickup" in card.next_step
    assert card.link == "https://www.somervillema.gov/trash"


def test_trash_allowed_item():
    card = judge(ItemIn(name="chip bag"), _rules("chip bag"), donation_orgs=[])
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
    card = judge(ItemIn(name="thing"), bad, donation_orgs=[])
    assert card.verdict == Stream.NOT_SURE
    assert card.link == "https://example.org"


def test_no_rule_is_not_sure():
    card = judge(ItemIn(name="garden gnome"), None, donation_orgs=[])
    assert card.verdict == Stream.NOT_SURE
    assert card.rule_ids == []


def test_uncovered_town_adds_note():
    rules = _rules("cardboard", town="worcester")
    card = judge(ItemIn(name="cardboard"), rules, donation_orgs=[])
    assert "aren't covered yet" in card.reason
    assert card.next_step.startswith("Put it in your curbside recycling bin.")


def test_sell_is_offered_for_usable_things_groups_would_take():
    rules = _rules("laptop")
    assert judge(ItemIn(name="laptop", condition=Condition.WORKS), rules, ORGS).sell
    assert judge(ItemIn(name="laptop", condition=Condition.WORN), rules, ORGS).sell
    # Not until we know it works, and never when it's broken.
    assert not judge(ItemIn(name="laptop"), rules, ORGS).sell
    broken = ItemIn(name="laptop", condition=Condition.BROKEN)
    assert not judge(broken, rules, ORGS).sell
    # Nobody buys a soda can.
    can = ItemIn(name="soda can", condition=Condition.WORKS)
    assert not judge(can, _rules("soda can"), ORGS).sell


def test_used_paper_napkin_is_trash_not_recycling():
    card = judge(ItemIn(name="paper napkin"), _rules("paper napkin"), donation_orgs=[])
    assert card.verdict == Stream.TRASH
    assert "can't be recycled" in card.next_step


def _card(name, town, condition=None):
    from wicked_sorted import orchestrator

    item = ItemIn(name=name, condition=condition)
    return orchestrator.sort_items([item], town)[0]


def test_milton_appliance_uses_large_item_sticker():
    card = _card("refrigerator", "Milton", Condition.BROKEN)
    assert card.verdict == Stream.SPECIAL_DROPOFF
    assert "$35 large-item sticker" in card.next_step
    assert card.places[0].name == "Milton Recycling Center"


def test_cambridge_battery_goes_to_recycling_center_with_directions():
    card = _card("phone battery", "Cambridge")
    assert card.next_step.startswith("Take it to Cambridge Recycling Center.")
    place = card.places[0]
    assert place.hours.startswith("Tue and Thu")
    assert place.directions_url == (
        "https://www.google.com/maps/dir/?api=1&destination="
        "147+Hampshire+St%2C+Cambridge%2C+MA+02139"
    )


def test_weston_recycling_goes_to_transfer_station():
    card = _card("soda can", "Weston")
    assert card.verdict == Stream.RECYCLE
    assert "Weston Transfer Station" in card.next_step


def test_weston_trash_names_payt_bags():
    card = _card("chip bag", "Weston")
    assert card.verdict == Stream.TRASH
    assert "pay-as-you-throw bags" in card.next_step


def test_boston_mattress_booking():
    card = _card("mattress", "Boston")
    assert "Book a mattress pickup on boston.gov" in card.next_step


def test_no_site_points_to_beyond_the_bin():
    card = _card("car battery", "Somerville")
    assert "Beyond the Bin" in card.next_step
    assert card.link == rules_pack.statewide_dropoff_link()
    assert card.places == []


def test_site_without_address_has_no_directions():
    card = _card("old laptop", "Boston", Condition.BROKEN)
    zero_waste_days = [p for p in card.places if p.name == "Boston Zero Waste Days"]
    assert zero_waste_days[0].directions_url == ""


def test_boston_has_year_round_electronics_dropoffs():
    card = _card("old laptop", "Boston", Condition.BROKEN)
    mapped = [p for p in card.places if p.lat and p.lng]
    assert {p.name for p in mapped} == {"Staples (Brighton)", "Best Buy (Dorchester)"}
    assert all(p.directions_url for p in mapped)


def test_greasy_pizza_box_still_recycles():
    card = orchestrator.sort_items(
        [ItemIn(name="pizza box", clean=False)], "Somerville"
    )[0]
    assert card.verdict == Stream.RECYCLE
    assert card.next_step.startswith("Scrape out the food first. Grease is OK.")


def test_greasy_can_still_recycles_after_rinse():
    card = orchestrator.sort_items(
        [ItemIn(name="soda can", clean=False)], "Somerville"
    )[0]
    assert card.verdict == Stream.RECYCLE
    assert card.next_step.startswith("Scrape out the food and rinse it first.")


def test_clean_chip_keeps_normal_answer():
    card = orchestrator.sort_items(
        [ItemIn(name="pizza box", clean=True)], "Somerville"
    )[0]
    assert card.verdict == Stream.RECYCLE
    assert "Remove all food" in card.next_step


def test_greasy_chip_ignored_for_non_food_items():
    card = orchestrator.sort_items(
        [ItemIn(name="newspaper", clean=False)], "Somerville"
    )[0]
    assert card.verdict == Stream.RECYCLE


def test_everyday_items_have_rules():
    for name in ["socks", "pizza box", "yogurt cup", "paint", "propane tank", "mug"]:
        assert _card(name, "Somerville").verdict != Stream.NOT_SURE, name


def test_hazardous_item_uses_its_own_instruction():
    card = _card("old medication", "Somerville")
    assert card.verdict == Stream.SPECIAL_DROPOFF
    assert card.next_step.startswith("Take it to a medicine drop-off kiosk")
    assert card.safety_tip.startswith("Never flush")


def test_reusable_trash_item_suggests_giving_it_away():
    card = _card("ceramic mug", "Somerville")
    assert card.verdict == Stream.TRASH
    assert card.next_step.startswith("If it's in good shape, donate it")


def test_bin_network_is_named_once_as_the_closest_bin():
    from wicked_sorted.skills import dropoff_finder

    sites = dropoff_finder.sites_for("ma.dropoff.textiles", "Boston")
    assert len(sites) > 30
    assert all(s.lat and s.lng for s in sites if not s.live_hours)
    card = judge(
        ItemIn(name="towel", condition=Condition.BROKEN),
        rules_pack.lookup("towel", "Boston"),
        donation_orgs=[],
        dropoff_sites=sites,
    )
    assert card.next_step.startswith(
        "Take it to the closest textile drop-off bin or Boston Zero Waste Days."
    )


def test_bins_skip_the_live_hours_lookup():
    from wicked_sorted.skills import dropoff_finder

    sites = dropoff_finder.sites_for("ma.dropoff.textiles", "Boston")
    assert not any(s.live_hours for s in sites if s.name == "Textile drop-off bin")
    assert "live_hours" not in sites[0].model_dump()
