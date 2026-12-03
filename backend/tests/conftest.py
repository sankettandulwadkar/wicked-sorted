import pytest

from wicked_sorted.skills import place_hours


@pytest.fixture(autouse=True)
def no_live_google(monkeypatch):
    """Tests never call Google; place_hours tests pass a fake fetch instead."""
    monkeypatch.delenv(place_hours.API_KEY_VAR, raising=False)
    place_hours.clear_cache()
