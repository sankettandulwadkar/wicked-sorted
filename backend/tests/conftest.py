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
