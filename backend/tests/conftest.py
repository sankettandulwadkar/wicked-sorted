import pytest

from wicked_sorted.skills import match_memory
from wicked_sorted.skills import place_hours
from wicked_sorted.skills import usage_limits


@pytest.fixture(autouse=True)
def no_live_google(monkeypatch):
    """Tests never call Google; place_hours tests pass a fake fetch instead."""
    monkeypatch.delenv(place_hours.API_KEY_VAR, raising=False)
    place_hours.clear_cache()


@pytest.fixture(autouse=True)
def no_live_matcher():
    """Tests never ask Claude to match names unless they pass a fake matcher."""
    from wicked_sorted.api.app import app
    from wicked_sorted.api.app import item_matcher

    app.dependency_overrides[item_matcher] = lambda: None
    yield
    app.dependency_overrides.pop(item_matcher, None)


@pytest.fixture(autouse=True)
def no_live_translator(monkeypatch):
    """Tests never ask Claude to translate unless they pass a fake translator."""
    from wicked_sorted.api.app import app
    from wicked_sorted.api.app import card_translator
    from wicked_sorted.skills import translations

    monkeypatch.delenv(translations.TABLE_VAR, raising=False)
    translations.use_store(translations.MemoryTranslations())
    from wicked_sorted.api.app import listing_writer_dep

    app.dependency_overrides[card_translator] = lambda: None
    app.dependency_overrides[listing_writer_dep] = lambda: None
    yield
    app.dependency_overrides.pop(card_translator, None)
    app.dependency_overrides.pop(listing_writer_dep, None)
    translations.use_store(None)


@pytest.fixture(autouse=True)
def fresh_match_memory(monkeypatch):
    """Every test starts with an empty, in-memory match memory."""
    monkeypatch.delenv(match_memory.TABLE_VAR, raising=False)
    match_memory.use_store(match_memory.MemoryStore())
    yield
    match_memory.use_store(None)


@pytest.fixture(autouse=True)
def fresh_usage_limits(monkeypatch):
    """Every test starts with fresh, in-memory usage counters."""
    monkeypatch.delenv(usage_limits.TABLE_VAR, raising=False)
    usage_limits.use_store(usage_limits.MemoryCounters())
    yield
    usage_limits.use_store(None)


@pytest.fixture(autouse=True)
def fresh_totals_and_reports(monkeypatch):
    """Every test starts with empty, in-memory totals and reports."""
    from wicked_sorted.skills import pilot_totals
    from wicked_sorted.skills import place_flags
    from wicked_sorted.skills import reports

    monkeypatch.delenv(pilot_totals.TABLE_VAR, raising=False)
    monkeypatch.delenv(reports.TABLE_VAR, raising=False)
    monkeypatch.delenv(place_flags.TABLE_VAR, raising=False)
    pilot_totals.use_store(pilot_totals.MemoryTotals())
    reports.use_store(reports.MemoryReports())
    place_flags.use_store(place_flags.MemoryFlags())
    yield
    pilot_totals.use_store(None)
    reports.use_store(None)
    place_flags.use_store(None)
