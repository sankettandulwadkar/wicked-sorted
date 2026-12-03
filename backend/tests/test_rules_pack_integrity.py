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
