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
    assert body["cards"][1]["places"][0]["name"] == "Second Chances"
    assert body["rules_town"] == "Somerville"
    assert body["rules_link"].startswith("https://")
    assert body["rules_checked"]


def test_sort_outside_pilot_towns():
    response = client.post(
        "/v1/sort", json={"town": "Worcester", "items": [{"name": "paper"}]}
    )
    body = response.json()
    assert body["town_covered"] is False
    assert body["rules_link"] == ""
    assert body["rules_checked"]


def test_sort_rejects_empty_items():
    response = client.post("/v1/sort", json={"town": "Somerville", "items": []})
    assert response.status_code == 422


def _photo_client(fake):
    from wicked_sorted.api.app import vision_client

    app.dependency_overrides[vision_client] = lambda: fake


def _post_photo(content_type="image/jpeg", data=b"img", town="Somerville"):
    return client.post(
        "/v1/sort/photo",
        files={"photo": ("pile.jpg", data, content_type)},
        data={"town": town},
    )


def test_photo_endpoint_returns_cards():
    from tests.fakes import FakeClient
    from wicked_sorted.agents.vision import VisionItem
    from wicked_sorted.agents.vision import VisionResult

    _photo_client(FakeClient(parsed=VisionResult(items=[VisionItem(name="paper")])))
    try:
        body = _post_photo().json()
    finally:
        app.dependency_overrides.clear()
    assert body["town_covered"] is True
    assert body["cards"][0]["verdict"] == "recycle"


def test_photo_endpoint_vision_failure_asks_retake():
    from tests.fakes import FakeClient

    _photo_client(FakeClient(stop_reason="refusal"))
    try:
        response = _post_photo()
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 502
    assert "retake" in response.json()["detail"]


def test_photo_endpoint_rejects_wrong_type():
    assert _post_photo(content_type="application/pdf").status_code == 415


def test_photo_endpoint_rejects_large_photo(monkeypatch):
    from wicked_sorted import config

    monkeypatch.setattr(config, "MAX_PHOTO_BYTES", 4)
    assert _post_photo(data=b"too big").status_code == 413


def test_vision_client_is_shared(monkeypatch):
    from wicked_sorted.api.app import vision_client

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    vision_client.cache_clear()
    try:
        assert vision_client() is vision_client()
    finally:
        vision_client.cache_clear()


def test_identify_lists_items_with_food_packaging_flag():
    from tests.fakes import FakeClient
    from wicked_sorted.agents.vision import VisionItem
    from wicked_sorted.agents.vision import VisionResult

    found = VisionResult(
        items=[
            VisionItem(name="soda can", count=2),
            VisionItem(name="jacket", condition="worn"),
        ]
    )
    _photo_client(FakeClient(parsed=found))
    try:
        response = client.post(
            "/v1/identify", files={"photo": ("pile.jpg", b"img", "image/jpeg")}
        )
    finally:
        app.dependency_overrides.clear()
    assert response.json()["items"] == [
        {"name": "soda can (x2)", "condition": None, "food_packaging": True},
        {"name": "jacket", "condition": "worn", "food_packaging": False},
    ]


def test_identify_vision_failure_asks_retake():
    from tests.fakes import FakeClient

    _photo_client(FakeClient(stop_reason="refusal"))
    try:
        response = client.post(
            "/v1/identify", files={"photo": ("pile.jpg", b"img", "image/jpeg")}
        )
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 502


def test_identify_rejects_wrong_type():
    response = client.post(
        "/v1/identify", files={"photo": ("a.pdf", b"x", "application/pdf")}
    )
    assert response.status_code == 415


def test_item_matcher_needs_a_key(monkeypatch):
    from wicked_sorted.api.app import item_matcher

    item_matcher.cache_clear()
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert item_matcher() is None
    item_matcher.cache_clear()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    assert callable(item_matcher())
    item_matcher.cache_clear()


def test_match_feedback_is_recorded():
    from wicked_sorted.skills import match_memory

    body = {"text": "hoodie", "name": "clothes", "correct": True}
    assert client.post("/v1/match/feedback", json=body).status_code == 204
    assert match_memory.learned_confidence("hoodie", "clothes") == 2 / 3


def test_match_feedback_rejects_unknown_names_and_skips_known_words():
    from wicked_sorted.skills import match_memory

    bad = {"text": "hoodie", "name": "hoverboard", "correct": True}
    assert client.post("/v1/match/feedback", json=bad).status_code == 422
    known = {"text": "soda can", "name": "clothes", "correct": True}
    assert client.post("/v1/match/feedback", json=known).status_code == 204
    assert match_memory.learned_confidence("soda can", "clothes") is None


def test_missing_item_is_logged(caplog):
    import logging

    with caplog.at_level(logging.INFO, logger="wicked_sorted.match"):
        response = client.post("/v1/match/missing", json={"text": "Coaster"})
    assert response.status_code == 204
    assert '"missing_rule"' in caplog.records[-1].getMessage()
    assert '"coaster"' in caplog.records[-1].getMessage()
