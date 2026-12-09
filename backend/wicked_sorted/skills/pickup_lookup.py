"""Pickup lookup: a home's trash and recycling days from the town's own schedule.

Pickup days in our towns differ by street, so the person types their address.
Every pilot town publishes its schedule through ReCollect, the service behind
Somerville's Waste Wizard, Boston's Trash Day app, Cambridge's collection
reminders and Recycle Right Milton. The address is sent there once to find the
home, and is never logged or stored, here or on the phone.
"""

from collections import Counter
from datetime import date
from datetime import timedelta
import re
from typing import Any, Callable, NamedTuple, Optional

import httpx

API = "https://api.recollect.net/api"
TIMEOUT_SECONDS = 5.0
# Weeks of the schedule read to work out the usual pickup days.
WEEKS = 6
UPCOMING = 3
MIN_SUGGEST = 4
MAX_SUGGESTIONS = 5
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

Get = Callable[[str, dict[str, str]], Any]


class Pickup(NamedTuple):
    """One upcoming pickup and what's collected that day."""

    day: date
    what: str


class Lookup(NamedTuple):
    """What the town's schedule says about one home."""

    place: str
    days: list[str]
    upcoming: list[Pickup]
    live_calendar: str


def _get(url: str, params: dict[str, str]) -> Any:
    response = httpx.get(url, params=params, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()


def _street(address: str) -> str:
    """The street part of an address; the town is already known."""
    return address.split(",")[0].strip()


def _is_pickup(flag: dict[str, Any]) -> bool:
    name = str(flag.get("name", "")).lower()
    # "recycling_center" is a drop-off day at the town's center, not a pickup.
    return ("trash" in name or "recycl" in name) and "center" not in name


def _label(names: list[str]) -> str:
    kinds = [
        k for k in ("Trash", "Recycling") if any(k.lower()[:6] in n for n in names)
    ]
    return " and ".join(kinds).capitalize()


def _pickups(events: list[dict[str, Any]]) -> dict[date, list[str]]:
    days: dict[date, list[str]] = {}
    for event in events:
        for flag in event.get("flags", []):
            if _is_pickup(flag):
                day = date.fromisoformat(event["day"])
                days.setdefault(day, []).append(str(flag["name"]).lower())
    return days


def _in_area(found: Any, area: str) -> list[dict[str, Any]]:
    return [p for p in found if isinstance(p, dict) and p.get("area_name") == area]


def _best(found: Any, area: str, street: str) -> Optional[dict[str, Any]]:
    """The town's home that is exactly this street address, else its first match.

    "93 Highland Ave" also brings up "93 Highland Rd", listed first.
    """
    places = _in_area(found, area)
    exact = [
        p for p in places if _street(str(p.get("name", ""))).lower() == street.lower()
    ]
    matches = exact or places
    return matches[0] if matches else None


def _clean_name(name: str) -> str:
    """Drops the 4-digit ZIP some towns add, like "26 Court St, Boston 2108"."""
    return re.sub(r" \d{4,5}$", "", name)


def suggest(area: str, text: str, get: Get = _get) -> list[str]:
    """Addresses in the town's schedule that start like the typed text."""
    street = _street(text)
    if len(street) < MIN_SUGGEST:
        return []
    try:
        found = get(
            f"{API}/areas/{area}/services/waste/address-suggest",
            {"q": street, "locale": "en"},
        )
        names = [_clean_name(str(p["name"])) for p in _in_area(found, area)]
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return []
    return list(dict.fromkeys(names))[:MAX_SUGGESTIONS]


def usual_days(days: list[date]) -> list[str]:
    """Weekdays with a pickup in at least half the weeks read.

    A pickup moved a day by a holiday shows up only once, so it doesn't count.
    """
    counts = Counter(d.weekday() for d in days)
    return [WEEKDAYS[w] for w in sorted(counts) if counts[w] >= WEEKS / 2]


def lookup(area: str, address: str, today: date, get: Get = _get) -> Optional[Lookup]:
    """The home's pickup days, or None if the town's schedule doesn't know it."""
    street = _street(address)
    if not street:
        return None
    try:
        found = get(
            f"{API}/areas/{area}/services/waste/address-suggest",
            {"q": street, "locale": "en"},
        )
        place = _best(found, area, street)
        if place is None:
            return None
        events = get(
            f"{API}/places/{place['place_id']}/services/{place['service_id']}/events",
            {
                "nomerge": "1",
                "after": today.isoformat(),
                "before": (today + timedelta(weeks=WEEKS)).isoformat(),
                "locale": "en",
            },
        ).get("events", [])
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        return None
    pickups = _pickups(events)
    feed = f"api.recollect.net/api/places/{place['place_id']}/services/"
    return Lookup(
        place=_clean_name(str(place.get("name", street))),
        days=usual_days(list(pickups)),
        upcoming=[
            Pickup(day, _label(pickups[day])) for day in sorted(pickups)[:UPCOMING]
        ],
        live_calendar=f"webcal://{feed}{place['service_id']}/events.en.ics",
    )
