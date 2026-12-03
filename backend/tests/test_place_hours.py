import httpx
import pytest

from wicked_sorted.models import Card
from wicked_sorted.models import Place
from wicked_sorted.models import Stream
from wicked_sorted.skills import place_hours

CENTER = Place(name="Cambridge Recycling Center", address="147 Hampshire St")
OPEN = {
    "currentOpeningHours": {"openNow": True, "nextCloseTime": "2026-12-05T21:00:00Z"},
    "nationalPhoneNumber": "(617) 349-4800",
    "utcOffsetMinutes": -300,
}


def _cards(*places):
    card = Card(item="battery", verdict=Stream.SPECIAL_DROPOFF, reason="", next_step="")
    card.places = list(places)
    return [card]


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv(place_hours.API_KEY_VAR, "test-key-not-real")


@pytest.mark.parametrize(
    "found, expected",
    [
        (OPEN, "Open now · closes 4 p.m."),
        ({"currentOpeningHours": {"openNow": True}}, "Open now"),
        (
            {
                "currentOpeningHours": {
                    "openNow": False,
                    "nextOpenTime": "2026-12-08T14:30:00Z",
                },
                "utcOffsetMinutes": -300,
            },
            "Closed now · opens Tue 9:30 a.m.",
        ),
        ({"currentOpeningHours": {"openNow": False}}, "Closed now"),
        ({"currentOpeningHours": {}}, ""),
        ({}, ""),
    ],
)
def test_open_status(found, expected):
    assert place_hours.open_status(found) == expected


def test_adds_status_and_phone(key):  # pylint: disable=unused-argument
    queries = []

    def fetch(query, api_key):
        queries.append((query, api_key))
        return OPEN

    cards = place_hours.add_live_hours(_cards(CENTER, Place(name="No address")), fetch)
    center, other = cards[0].places
    assert center.open_status == "Open now · closes 4 p.m."
    assert center.phone == "(617) 349-4800"
    assert other.open_status == ""
    assert queries == [
        ("Cambridge Recycling Center, 147 Hampshire St", "test-key-not-real")
    ]


def test_caches_lookups(key):  # pylint: disable=unused-argument
    calls = []

    def fetch(query, api_key):
        calls.append(query)
        return OPEN

    place_hours.add_live_hours(_cards(CENTER), fetch)
    place_hours.add_live_hours(_cards(CENTER), fetch)
    assert len(calls) == 1


def test_google_failure_keeps_card(key):  # pylint: disable=unused-argument
    def fetch(query, api_key):
        raise httpx.ConnectTimeout("slow")

    cards = place_hours.add_live_hours(_cards(CENTER), fetch)
    assert cards[0].places[0].open_status == ""


def test_no_match_leaves_place(key):  # pylint: disable=unused-argument
    cards = place_hours.add_live_hours(_cards(CENTER), lambda q, k: None)
    assert cards[0].places[0] == CENTER


def test_skipped_without_key():
    def fetch(query, api_key):
        raise AssertionError("should not call Google")

    assert place_hours.add_live_hours(_cards(CENTER), fetch)[0].places[0] == CENTER


def test_fetch_sends_field_mask(monkeypatch):
    sent = {}

    def post(url, json, headers, timeout):
        sent.update(url=url, json=json, headers=headers)
        return httpx.Response(
            200, json={"places": [OPEN]}, request=httpx.Request("POST", url)
        )

    monkeypatch.setattr(httpx, "post", post)
    assert place_hours._fetch("Center", "k") == OPEN  # pylint: disable=protected-access
    assert sent["headers"]["X-Goog-FieldMask"] == place_hours.FIELD_MASK
    assert sent["json"] == {"textQuery": "Center", "pageSize": 1}


def test_fetch_no_results(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "post",
        lambda url, **_: httpx.Response(
            200, json={}, request=httpx.Request("POST", url)
        ),
    )
    assert (
        place_hours._fetch("Nowhere", "k") is None
    )  # pylint: disable=protected-access
