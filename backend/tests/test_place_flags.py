from fastapi.testclient import TestClient

from wicked_sorted import orchestrator
from wicked_sorted.api.app import app
from wicked_sorted.models import Card
from wicked_sorted.models import ItemIn
from wicked_sorted.models import Place
from wicked_sorted.models import Stream
from wicked_sorted.skills import place_flags

BIN = {"name": "Textile drop-off bin", "address": "115 Harvard Ave, Allston, MA"}


def _report(client, phone, **place):
    return client.post(
        "/v1/report",
        json={
            "town": "Boston",
            "item": "winter coat",
            "verdict": "special_dropoff",
            "reason": "place_wrong",
            **place,
        },
        headers={"X-Install-Id": phone},
    )


def _card(*places):
    return Card(
        item="coat", verdict=Stream.DONATE, reason="", next_step="", places=list(places)
    )


def test_two_different_phones_flag_a_place():
    client = TestClient(app)
    assert (
        _report(
            client, "phone-1", place=BIN["name"], address=BIN["address"]
        ).status_code
        == 204
    )
    one = place_flags.mark_reported([_card(Place(**BIN))], "Boston")
    assert not one[0].places[0].reported_closed
    # The same phone again doesn't count twice.
    _report(client, "phone-1", place=BIN["name"], address=BIN["address"])
    assert (
        not place_flags.mark_reported([_card(Place(**BIN))], "Boston")[0]
        .places[0]
        .reported_closed
    )
    _report(client, "phone-2", place="textile  drop-off BIN", address=BIN["address"])
    other = Place(name=BIN["name"], address="2-4 Fidelis Way, Brighton, MA")
    cards = place_flags.mark_reported([_card(Place(**BIN), other)], "Boston")
    assert cards[0].places[0].reported_closed
    # Another bin with the same name, and the same bin in another town, are fine.
    assert not cards[0].places[1].reported_closed
    assert (
        not place_flags.mark_reported([_card(Place(**BIN))], "Somerville")[0]
        .places[0]
        .reported_closed
    )


def test_wrong_answer_reports_flag_nothing():
    client = TestClient(app)
    for phone in ("a", "b"):
        client.post(
            "/v1/report",
            json={
                "town": "Boston",
                "item": "x",
                "verdict": "trash",
                "reason": "wrong_bin",
                "place": BIN["name"],
            },
            headers={"X-Install-Id": phone},
        )
    assert (
        place_flags.store().counts([place_flags.key("Boston", BIN["name"], "")]) == {}
    )


def test_fingerprints_differ_by_place():
    a = place_flags.fingerprint(place_flags.key("Boston", "A", ""), "phone-1")
    b = place_flags.fingerprint(place_flags.key("Boston", "B", ""), "phone-1")
    assert a != b and len(a) == 16


def test_sorted_cards_carry_the_flag():
    store = place_flags.store()
    card = orchestrator.sort_items(
        [ItemIn(name="winter coat", condition="works")], "Boston"
    )[0]
    first = card.places[0]
    place_key = place_flags.key("Boston", first.name, first.address)
    store.add(place_key, "x")
    store.add(place_key, "y")
    again = orchestrator.sort_items(
        [ItemIn(name="winter coat", condition="works")], "Boston"
    )[0]
    assert again.places[0].reported_closed
    assert again.model_dump()["places"][0]["reported_closed"] is True


def test_a_broken_flag_lookup_never_stops_an_answer():
    class Broken(place_flags.MemoryFlags):
        def counts(self, place_keys):
            raise RuntimeError("down")

    place_flags.use_store(Broken())
    cards = place_flags.mark_reported([_card(Place(**BIN))], "Boston")
    assert not cards[0].places[0].reported_closed
    assert place_flags.mark_reported([_card()], "Boston")[0].places == []


class FakeTable:
    name = "flags"

    def __init__(self):
        self.rows = {}
        self.meta = type("Meta", (), {"client": self})()

    def update_item(self, Key, ExpressionAttributeValues, **kwargs):
        row = self.rows.setdefault(Key["pk"], {"pk": Key["pk"], "reporters": set()})
        row["reporters"] |= ExpressionAttributeValues[":r"]
        row["expires"] = ExpressionAttributeValues[":e"]

    def batch_get_item(self, RequestItems):
        keys = [k["pk"] for k in RequestItems["flags"]["Keys"]]
        assert len(keys) <= 100
        return {"Responses": {"flags": [self.rows[k] for k in keys if k in self.rows]}}


def test_dynamo_flags_add_and_count_in_chunks():
    table = FakeTable()
    flags = place_flags.DynamoFlags(table)
    flags.add("k1", "a")
    flags.add("k1", "b")
    flags.add("k1", "a")
    flags.add("k2", "a")
    many = [f"none{i}" for i in range(150)] + ["k1", "k2"]
    assert flags.counts(many) == {"k1": 2, "k2": 1}
    assert table.rows["k1"]["expires"] > 0
