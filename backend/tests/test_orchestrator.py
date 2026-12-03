import asyncio

import anthropic
import httpx2
import pytest

from tests.fakes import FakeClient
from wicked_sorted import config
from wicked_sorted import orchestrator
from wicked_sorted.agents.vision import VisionError
from wicked_sorted.agents.vision import VisionItem
from wicked_sorted.agents.vision import VisionResult
from wicked_sorted.models import Condition
from wicked_sorted.models import Stream


def _photo(client):
    return asyncio.run(
        orchestrator.sort_photo(client, b"x", "image/jpeg", "Somerville", 20.0)
    )


def test_photo_items_become_cards():
    result = VisionResult(
        items=[
            VisionItem(name="cardboard box"),
            VisionItem(name="soda can", count=4),
            VisionItem(name="jacket", condition=Condition.WORKS),
        ]
    )
    cards = _photo(FakeClient(parsed=result))
    assert [c.verdict for c in cards] == [Stream.RECYCLE, Stream.RECYCLE, Stream.DONATE]
    assert cards[1].item == "soda can (x4)"


def test_api_error_stops_scan():
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    error = anthropic.APIConnectionError(request=request)
    with pytest.raises(VisionError):
        _photo(FakeClient(error=error))


def test_timeout_stops_scan(monkeypatch):
    class Slow(FakeClient):
        def __init__(self):
            super().__init__()

            async def parse(**_):
                await asyncio.sleep(1)

            self.messages.parse = parse

    monkeypatch.setattr(config, "VISION_TIMEOUT_SECONDS", 0.01)
    with pytest.raises(VisionError):
        _photo(Slow())
