"""Vision agent: names each item in a photo, with its condition and material."""

import base64
from typing import Any, cast, Optional

import anthropic
from anthropic.types import ImageBlockParam
from anthropic.types import MessageParam
from anthropic.types import OutputConfigParam
from pydantic import BaseModel
from pydantic import Field

from wicked_sorted import config
from wicked_sorted.models import Condition
from wicked_sorted.skills import spend

PROMPT = """You help Massachusetts residents get rid of things responsibly.
List each separate item in this photo that someone might donate, recycle, drop off
or throw away. Use short, everyday names ("aluminum can", "cardboard box",
"laptop", "jacket"). For each item give its condition: "works" if it looks usable
and intact, "worn" if usable but visibly used, "broken" if damaged, or null if you
can't tell. Give the main material when it's clear. Group identical items into one
entry with a count. Ignore people, pets, furniture that is clearly part of the room,
and background. If there are no items, return an empty list."""


class VisionItem(BaseModel):
    """One item the Vision agent found."""

    name: str = Field(description="Short, everyday item name")
    count: int = Field(default=1, ge=1)
    condition: Optional[Condition] = None
    material: Optional[str] = None


class VisionResult(BaseModel):
    """Everything the Vision agent found in one photo."""

    items: list[VisionItem]


class VisionError(Exception):
    """The photo couldn't be read; the user should retake it."""


async def identify_items(
    client: anthropic.AsyncAnthropic, photo: bytes, media_type: str
) -> list[VisionItem]:
    """Returns the items in a photo, at most MAX_ITEMS_PER_PILE of them."""
    image: ImageBlockParam = {
        "type": "image",
        "source": {
            "type": "base64",
            "media_type": cast(Any, media_type),
            "data": base64.standard_b64encode(photo).decode("ascii"),
        },
    }
    message: MessageParam = {
        "role": "user",
        "content": [image, {"type": "text", "text": PROMPT}],
    }
    output_config = cast(OutputConfigParam, {"effort": config.VISION_EFFORT})
    response = await client.messages.parse(
        model=config.VISION_MODEL,
        max_tokens=4000,
        output_config=output_config,
        output_format=VisionResult,
        messages=[message],
    )
    spend.record(config.VISION_MODEL, response)
    if response.stop_reason != "end_turn":
        raise VisionError(f"Vision stopped early: {response.stop_reason}")
    parsed = response.parsed_output
    if not isinstance(parsed, VisionResult):
        raise VisionError("Vision returned no items list.")
    return parsed.items[: config.MAX_ITEMS_PER_PILE]
