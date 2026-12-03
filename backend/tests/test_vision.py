import asyncio

import pytest

from tests.fakes import FakeClient
from wicked_sorted import config
from wicked_sorted.agents.vision import identify_items
from wicked_sorted.agents.vision import VisionError
from wicked_sorted.agents.vision import VisionItem
from wicked_sorted.agents.vision import VisionResult


def _run(coro):
    return asyncio.run(coro)


def test_returns_items_and_sends_image():
    result = VisionResult(items=[VisionItem(name="soda can", count=3)])
    client = FakeClient(parsed=result)
    items = _run(identify_items(client, b"img", "image/jpeg"))
    assert items[0].name == "soda can"
    call = client.messages.calls[0]
    assert call["model"] == config.VISION_MODEL
    image = call["messages"][0]["content"][0]
    assert image["source"]["media_type"] == "image/jpeg"
    assert image["source"]["data"] == "aW1n"


def test_caps_items_per_pile():
    many = VisionResult(items=[VisionItem(name=f"thing {i}") for i in range(50)])
    items = _run(identify_items(FakeClient(parsed=many), b"x", "image/png"))
    assert len(items) == config.MAX_ITEMS_PER_PILE


def test_refusal_is_an_error():
    client = FakeClient(parsed=None, stop_reason="refusal")
    with pytest.raises(VisionError):
        _run(identify_items(client, b"x", "image/png"))


def test_missing_parse_is_an_error():
    client = FakeClient(parsed=None)
    with pytest.raises(VisionError):
        _run(identify_items(client, b"x", "image/png"))
