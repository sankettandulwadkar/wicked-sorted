import json

import pytest

from wicked_sorted.models import Stream
from wicked_sorted.skills import rules_pack


@pytest.mark.parametrize(
    "text,rule_id",
    [
        ("Aluminum can", "ma.recycle.aluminum_can"),
        ("soda cans", "ma.recycle.aluminum_can"),
        ("Can I recycle Styrofoam?", "ma.trash.foam"),
        ("where do I donate my old jacket", "ma.dropoff.textiles"),
        ("a car battery", "ma.dropoff.lead_acid_battery"),
        ("rechargeable battery", "ma.dropoff.lithium_battery"),
        ("paper napkin", "ma.trash.paper_towel"),
        ("newspaper", "ma.recycle.paper"),
    ],
)
def test_find_category(text, rule_id):
    category = rules_pack.find_category(text)
    assert category is not None
    assert category.rule_id == rule_id


def test_unknown_item_has_no_category():
    assert rules_pack.find_category("garden gnome") is None


def test_lookup_in_pilot_town_uses_overlay():
    answer = rules_pack.lookup("cardboard box", "Somerville")
    assert answer is not None
    assert answer.town_covered
    assert answer.recycling_bin == "Zero-Sort recycling cart"
    assert answer.town_link.startswith("https://www.somervillema.gov")


def test_lookup_outside_pilot_uses_statewide():
    answer = rules_pack.lookup("cardboard", "Worcester")
    assert answer is not None
    assert not answer.town_covered
    assert answer.recycling_bin == ""


def test_lookup_unknown_item():
    assert rules_pack.lookup("garden gnome", "Somerville") is None


@pytest.mark.parametrize("town", ["../state", "Some/where", ""])
def test_bad_town_names_are_not_covered(town):
    assert rules_pack.load_town_overlay(town) is None


def test_overlay_override_applies(tmp_path, monkeypatch):
    towns = tmp_path / "towns"
    towns.mkdir()
    (tmp_path / "state.json").write_text(
        (rules_pack.RULES_DIR / "state.json").read_text(), encoding="utf-8"
    )
    overlay = {
        "town": "testville",
        "last_updated": "2026-12-01",
        "overrides": {"ma.trash.foam": {"stream": "special_dropoff"}},
    }
    (towns / "testville.json").write_text(json.dumps(overlay), encoding="utf-8")
    monkeypatch.setattr(rules_pack, "RULES_DIR", tmp_path)
    rules_pack.load_state_pack.cache_clear()
    rules_pack.load_town_overlay.cache_clear()
    try:
        answer = rules_pack.lookup("styrofoam", "testville")
        assert answer is not None
        assert answer.category.stream == Stream.SPECIAL_DROPOFF
    finally:
        rules_pack.load_state_pack.cache_clear()
        rules_pack.load_town_overlay.cache_clear()


def test_receipts_go_in_the_trash():
    category = rules_pack.find_category("receipts")
    assert category is not None and category.stream == Stream.TRASH


def test_common_electronics_match_without_claude():
    for name in [
        "wireless mouse",
        "charging cable",
        "power strip",
        "smartwatch",
        "portable ssd",
    ]:
        category = rules_pack.find_category(name)
        assert (
            category is not None and category.rule_id == "ma.dropoff.small_electronics"
        ), name
