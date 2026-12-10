import anthropic
from fastapi.testclient import TestClient
import httpx2

from tests.test_item_matcher import SyncClient
from wicked_sorted.agents import listing_writer
from wicked_sorted.agents.listing_writer import Listing
from wicked_sorted.agents.listing_writer import ListingRequest
from wicked_sorted.api.app import app
from wicked_sorted.api.app import listing_writer_dep
from wicked_sorted.skills import pilot_totals
from wicked_sorted.skills import usage_limits

LISTING = Listing(
    title="Winter coat, [size]",
    description="Warm [brand] winter coat. Works great. Local pickup only.",
)


def test_claude_writes_a_listing_without_a_price_in_the_chosen_language():
    client = SyncClient(parsed=LISTING)
    request = ListingRequest(item="winter coat", condition="worn", lang="es")
    assert listing_writer.write_listing(client, request) == LISTING
    prompt = client.messages.calls[0]["messages"][0]["content"]
    assert "Item: winter coat" in prompt
    assert "shows some wear" in prompt
    assert "in Spanish" in prompt
    assert "Never mention a price, value" in prompt
    assert "Never invent a brand" in prompt


def test_a_bad_answer_means_no_listing():
    request = ListingRequest(item="lamp")
    empty = Listing(title=" ", description="x")
    assert listing_writer.write_listing(SyncClient(parsed=empty), request) is None
    cut_off = SyncClient(parsed=LISTING, stop_reason="max_tokens")
    assert listing_writer.write_listing(cut_off, request) is None
    error = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://x"))
    assert listing_writer.write_listing(SyncClient(error=error), request) is None


def test_the_listing_endpoint_counts_and_limits():
    asked = []

    def writer(request):
        asked.append(request)
        return LISTING

    app.dependency_overrides[listing_writer_dep] = lambda: writer
    client = TestClient(app)
    body = client.post(
        "/v1/listing",
        json={"item": "winter coat", "condition": "works", "lang": "pt"},
        headers={"X-Install-Id": "phone-1"},
    ).json()
    assert body == LISTING.model_dump()
    assert asked[0].lang == "pt"
    totals = pilot_totals.store().all()
    assert sum(v for k, v in totals.items() if k.endswith("action#write_listing")) == 1
    for _ in range(usage_limits.LIMITS["listing"][0] - 1):
        client.post(
            "/v1/listing", json={"item": "x"}, headers={"X-Install-Id": "phone-1"}
        )
    over = client.post(
        "/v1/listing", json={"item": "x"}, headers={"X-Install-Id": "phone-1"}
    )
    assert over.status_code == 429
    bad = client.post("/v1/listing", json={"item": "x", "condition": "broken"})
    assert bad.status_code == 422


def test_no_listing_gives_the_try_back():
    app.dependency_overrides[listing_writer_dep] = lambda: (lambda request: None)
    client = TestClient(app)
    for _ in range(usage_limits.LIMITS["listing"][0] + 2):
        response = client.post(
            "/v1/listing", json={"item": "lamp"}, headers={"X-Install-Id": "phone-2"}
        )
        assert response.status_code == 502
    assert "couldn't write a listing" in response.json()["detail"]
