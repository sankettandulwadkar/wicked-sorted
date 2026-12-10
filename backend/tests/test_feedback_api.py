from fastapi.testclient import TestClient

from wicked_sorted.api.app import app
from wicked_sorted.skills import pilot_totals
from wicked_sorted.skills import reports

client = TestClient(app)
PHONE = {"x-install-id": "phone-1"}


def _counts():
    # Keys are "YYYY-MM-DD#event"; drop the day.
    return {k.split("#", 1)[1]: v for k, v in pilot_totals.store().all().items()}


def test_thumbs_and_taps_are_counted_without_who():
    for name in ("thumbs_up#recycle", "thumbs_up#recycle", "action#directions"):
        assert (
            client.post("/v1/event", json={"name": name}, headers=PHONE).status_code
            == 204
        )
    assert _counts() == {"thumbs_up#recycle": 2, "action#directions": 1}
    assert not any("phone-1" in key for key in pilot_totals.store().all())


def test_unknown_events_are_refused():
    response = client.post("/v1/event", json={"name": "my-address#12 Elm St"})
    assert response.status_code == 422
    assert pilot_totals.store().all() == {}


def test_typed_searches_are_counted():
    client.post(
        "/v1/sort",
        json={"town": "Somerville", "items": [{"name": "soda can"}], "typed": True},
        headers=PHONE,
    )
    assert _counts() == {"search": 1}


def test_a_report_keeps_what_was_shown_but_not_who():
    body = {
        "town": "Boston",
        "item": "winter coat",
        "verdict": "donate",
        "rule_ids": ["ma.dropoff.textiles"],
        "place": "Second Chances",
        "reason": "place_wrong",
        "note": "  The bin   was removed.\n",
    }
    assert client.post("/v1/report", json=body, headers=PHONE).status_code == 204
    [saved] = reports.store().saved
    assert saved["item"] == "winter coat" and saved["reason"] == "place_wrong"
    assert saved["note"] == "The bin was removed."
    assert saved["expires"] > 0 and len(saved["id"]) == 32
    assert "phone-1" not in str(saved)


def test_a_report_needs_a_known_reason_and_a_short_note():
    body = {"town": "Boston", "item": "x", "verdict": "trash", "reason": "spam"}
    assert client.post("/v1/report", json=body).status_code == 422
    body.update(reason="other", note="x" * 301)
    assert client.post("/v1/report", json=body).status_code == 422
