"""Rules-pack tests: every rule must be well formed and safe."""

from wicked_sorted.models import Category
from wicked_sorted.models import Stream
from wicked_sorted.skills import rules_pack
from wicked_sorted.skills.hazard_check import trash_forbidden


def _categories():
    return [
        Category(**raw) for raw in rules_pack.load_state_pack()["categories"].values()
    ]


def test_rule_ids_are_unique():
    ids = [c.rule_id for c in _categories()]
    assert len(ids) == len(set(ids))


def test_names_are_lowercase_and_unique():
    names = [n for c in _categories() for n in c.names]
    assert all(n == n.lower() for n in names)
    assert len(names) == len(set(names))


def test_no_trash_rule_for_forbidden_items():
    for category in _categories():
        if trash_forbidden(category):
            assert category.stream != Stream.TRASH, category.rule_id


def test_every_source_is_listed():
    sources = rules_pack.load_state_pack()["sources"]
    for category in _categories():
        assert category.source in sources, category.rule_id


def test_every_town_site_accepts_known_rule_ids():
    rule_ids = {c.rule_id for c in _categories()}
    for town in ["boston", "cambridge", "milton", "somerville", "weston"]:
        overlay = rules_pack.load_town_overlay(town)
        assert overlay is not None, town
        for site in overlay["dropoff_sites"]:
            assert set(site["accepts"]) <= rule_ids, (town, site["name"])
        for key in overlay["bulky"]:
            assert key == "default" or key in rule_ids, (town, key)


def test_every_category_says_what_belongs_in_it():
    for category in _categories():
        assert category.kind.endswith("."), category.rule_id
