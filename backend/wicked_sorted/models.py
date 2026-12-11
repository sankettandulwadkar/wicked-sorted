"""Shared data models returned by skills and agents."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel
from pydantic import Field


class Stream(str, Enum):
    """Where an item should go."""

    DONATE = "donate"
    RECYCLE = "recycle"
    SPECIAL_DROPOFF = "special_dropoff"
    TRASH = "trash"
    NOT_SURE = "not_sure"


class Condition(str, Enum):
    """Condition chips the user can tap on the Confirm items screen."""

    WORKS = "works"
    WORN = "worn"
    BROKEN = "broken"


class Category(BaseModel):
    """One item category from the rules pack."""

    rule_id: str
    names: list[str]
    kind: str = Field(default="", description="What belongs here, for the matcher")
    stream: Stream
    prep: str = ""
    hazardous: bool = False
    trash_banned: bool = False
    donatable: bool = False
    bulky: bool = False
    safety_tip: str = ""
    source: str = ""
    instruction: str = Field(
        default="", description="Replaces the generic next step for this item"
    )
    greasy_prep: str = Field(
        default="", description="Shown first when food packaging is marked Greasy"
    )


class RuleAnswer(BaseModel):
    """What the rules pack says about one item in one town."""

    category: Category
    town_covered: bool
    last_updated: str
    recycling_bin: str = ""
    recycle_instruction: str = ""
    trash_rule: str = ""
    bulky_instruction: str = ""
    town_link: str = ""


class ItemIn(BaseModel):
    """An item as named by the user or the Vision agent."""

    name: str = Field(min_length=1, max_length=120)
    condition: Optional[Condition] = None
    clean: Optional[bool] = Field(
        default=None, description="False when the user marks food packaging Greasy"
    )


class FoundItem(BaseModel):
    """An item from a photo, shown on the Confirm items screen."""

    name: str
    condition: Optional[Condition] = None
    food_packaging: bool = Field(
        default=False, description="True when Clean / Greasy chips apply"
    )
    label: str = Field(
        default="", description="The name in the app's language, for display"
    )


class Place(BaseModel):
    """An organization or site shown on a card."""

    name: str
    note: str = ""
    website: str = ""
    address: str = ""
    hours: str = ""
    directions_url: str = ""
    action_label: str = Field(
        default="",
        description="Next step when there's no one address: Find a bin, Book a pickup",
    )
    action_url: str = ""
    open_status: str = ""
    phone: str = ""
    lat: Optional[float] = Field(
        default=None, description="Map position, so the phone can sort by distance"
    )
    lng: Optional[float] = None
    reported_closed: bool = Field(
        default=False, description="Two or more people said it's closed or wrong"
    )
    live_hours: bool = Field(
        default=True, exclude=True, description="False for bins: no Google lookup"
    )


class Card(BaseModel):
    """One result card shown to the user."""

    item: str
    verdict: Stream
    reason: str
    next_step: str
    rule_ids: list[str] = Field(default_factory=list)
    safety_tip: str = ""
    question: str = ""
    sell: bool = Field(
        default=False, description="Show the quiet 'Want to sell it instead?' link"
    )
    condition: Optional[Condition] = Field(
        default=None, description="As the user or the photo said; for the listing"
    )
    places: list[Place] = Field(default_factory=list)
    last_updated: str = ""
    link: str = ""
    suggestions: list[str] = Field(
        default_factory=list, description="Other names the user may have meant"
    )
    matched_as: str = Field(
        default="", description="The known item a typed word was read as"
    )
    match_confidence: float = 0.0
    match_learned: bool = False
    names: dict[str, str] = Field(
        default_factory=dict,
        description="Item names in the app's language, keyed by the English name",
    )
