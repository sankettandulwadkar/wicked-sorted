"""Donation list: which approved organizations accept an item.

This is the list half of the Donation finder. Live open status and phone come
from the place_hours skill, for organizations with a drop-off address.
"""

from functools import lru_cache
import json
from typing import Optional

from pydantic import BaseModel
from pydantic import Field

from wicked_sorted.models import Place
from wicked_sorted.skills import rules_pack
from wicked_sorted.skills.dropoff_finder import directions_url

MAX_ORGS = 3


class DonationOrg(BaseModel):
    """One approved donation organization."""

    id: str
    name: str
    towns: list[str]
    accepts: list[str] = Field(description="Rule IDs this organization takes")
    other_items: list[str] = Field(default_factory=list)
    note: str = ""
    website: str = ""
    address: str = ""
    hours: str = ""
    source: str = ""
    action_label: str = ""
    action_url: str = ""
    lat: Optional[float] = None
    lng: Optional[float] = None


@lru_cache(maxsize=1)
def organizations() -> list[DonationOrg]:
    """Returns the approved organizations, in list order."""
    path = rules_pack.RULES_DIR / "donation_orgs.json"
    with path.open(encoding="utf-8") as handle:
        raw = json.load(handle)["organizations"]
    return [DonationOrg(**org) for org in raw]


def orgs_for(rule_id: str, town: str) -> list[Place]:
    """Returns up to three organizations that accept the item's rule ID.

    Organizations serving the user's town come first; the rest keep list order.
    """
    slug = town.strip().lower().replace(" ", "_")
    matches = [o for o in organizations() if rule_id in o.accepts]
    matches.sort(key=lambda o: slug not in o.towns)
    return [
        Place(
            name=o.name,
            note=o.note,
            website=o.website,
            address=o.address,
            hours=o.hours,
            directions_url=directions_url(o.address),
            action_label=o.action_label,
            action_url=o.action_url,
            lat=o.lat,
            lng=o.lng,
        )
        for o in matches[:MAX_ORGS]
    ]
