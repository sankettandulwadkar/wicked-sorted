from fastapi.testclient import TestClient

from wicked_sorted.api.app import app

client = TestClient(app)


def test_health():
    assert client.get("/v1/health").json() == {"status": "ok"}


def test_sort_returns_one_card_per_item():
    response = client.post(
        "/v1/sort",
        json={
            "town": "Somerville",
            "items": [
                {"name": "cardboard box"},
                {"name": "jacket", "condition": "works"},
                {"name": "garden gnome"},
            ],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["town_covered"] is True
    assert [c["verdict"] for c in body["cards"]] == ["recycle", "donate", "not_sure"]


def test_sort_outside_pilot_towns():
    response = client.post(
        "/v1/sort", json={"town": "Worcester", "items": [{"name": "paper"}]}
    )
    assert response.json()["town_covered"] is False


def test_sort_rejects_empty_items():
    response = client.post("/v1/sort", json={"town": "Somerville", "items": []})
    assert response.status_code == 422
