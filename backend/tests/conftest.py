import pytest

from wicked_sorted.skills import match_memory
from wicked_sorted.skills import place_hours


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
