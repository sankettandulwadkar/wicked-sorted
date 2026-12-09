from datetime import date

from fastapi.testclient import TestClient
import httpx
import pytest

from wicked_sorted.api import app as api
from wicked_sorted.skills import pickup_lookup
from wicked_sorted.skills.pickup_lookup import Pickup

client = TestClient(api.app)
TODAY = date(2026, 12, 4)
PLACE = {
    "area_name": "Boston",
    "name": "26 Court St, Boston 2108",
    "place_id": "P1",
    "service_id": 310,
}


def _event(day: str, *names: str) -> dict:
    return {"day": day, "flags": [{"name": n} for n in names]}


# Boston-style: Monday and Friday, with a holiday week that moves Friday to Saturday.
EVENTS = [
    _event("2026-12-07", "Trash", "Recycling"),
    _event("2026-12-11", "Trash", "Recycling"),
    _event("2026-12-12", "recycling_center"),
    _event("2026-12-14", "Trash", "YardWaste", "Recycling"),
    _event("2026-12-18", "Trash"),
    _event("2026-12-21", "Trash", "Recycling"),
    _event("2026-12-25", "holiday"),
    _event("2026-12-26", "Trash", "Recycling"),
    _event("2026-12-28", "Trash", "Recycling"),
    _event("2027-01-01", "holiday"),
    _event("2027-01-02", "Trash", "Recycling"),
    _event("2027-01-04", "Trash", "Recycling"),
    _event("2027-01-08", "Trash", "Recycling"),
    _event("2027-01-11", "Sweeping_12AM_6AM_EVEN"),
]


def fake_get(places=(PLACE,), events=EVENTS):
    calls = []

    def get(url, params):
        calls.append((url, params))
        if url.endswith("address-suggest"):
            return list(places)
        return {"events": events}

    get.calls = calls
    return get


def test_finds_the_usual_days_and_next_pickups():
    get = fake_get()
    found = pickup_lookup.lookup("Boston", "26 Court St, Boston, MA 02108", TODAY, get)
    assert found.place == "26 Court St, Boston"
    assert found.days == ["mon", "fri"]
    assert found.upcoming == [
        Pickup(date(2026, 12, 7), "Trash and recycling"),
        Pickup(date(2026, 12, 11), "Trash and recycling"),
        Pickup(date(2026, 12, 14), "Trash and recycling"),
    ]
    assert found.live_calendar == (
        "webcal://api.recollect.net/api/places/P1/services/310/events.en.ics"
    )
    # Only the street goes to the schedule service; the town is already known.
    assert get.calls[0][1]["q"] == "26 Court St"


def test_a_home_in_another_town_is_not_found():
    get = fake_get(places=[{**PLACE, "area_name": "Somerville"}])
    assert pickup_lookup.lookup("Boston", "93 Highland Ave", TODAY, get) is None


def test_an_empty_street_is_not_sent():
    get = fake_get()
    assert pickup_lookup.lookup("Boston", " , Boston", TODAY, get) is None
    assert get.calls == []


def test_a_schedule_service_error_is_not_found():
    def broken(url, params):
        raise httpx.ConnectError("down")

    assert pickup_lookup.lookup("Boston", "26 Court St", TODAY, broken) is None


def test_trash_only_days_are_labelled():
    assert pickup_lookup._label(["trash"]) == "Trash"
    assert pickup_lookup._label(["recycling"]) == "Recycling"


@pytest.fixture
def boston_schedule(monkeypatch):
    found = pickup_lookup.Lookup(
        "26 Court St, Boston",
        ["mon", "fri"],
        [Pickup(date(2026, 12, 7), "Trash and recycling")],
        "webcal://example.org/feed.ics",
    )
    seen = []

    def lookup(area, address, today):
        seen.append((area, address))
        return found

    monkeypatch.setattr(pickup_lookup, "lookup", lookup)
    return seen


def test_lookup_endpoint(boston_schedule):
    body = client.post(
        "/v1/pickup/lookup", json={"town": "Boston", "address": "26 Court St"}
    ).json()
    assert boston_schedule == [("Boston", "26 Court St")]
    assert body == {
        "found": True,
        "place": "26 Court St, Boston",
        "days": ["mon", "fri"],
        "upcoming": [{"date": "2026-12-07", "what": "Trash and recycling"}],
        "live_calendar": "webcal://example.org/feed.ics",
    }


def test_lookup_endpoint_for_a_town_without_pickup(boston_schedule):
    body = client.post(
        "/v1/pickup/lookup", json={"town": "Weston", "address": "1 Town House Rd"}
    ).json()
    assert body["found"] is False
    assert boston_schedule == []


def test_lookup_endpoint_when_the_home_is_not_found(monkeypatch):
    monkeypatch.setattr(pickup_lookup, "lookup", lambda area, address, today: None)
    body = client.post(
        "/v1/pickup/lookup", json={"town": "Milton", "address": "1 Nowhere Rd"}
    ).json()
    assert body == {
        "found": False,
        "place": "",
        "days": [],
        "upcoming": [],
        "live_calendar": "",
    }
