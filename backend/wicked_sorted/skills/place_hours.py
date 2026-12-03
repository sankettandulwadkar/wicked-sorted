"""Place hours: live open-now status and phone from Google Places (New).

Static hours from the rules pack stay on the card. This skill only adds what
changes: "Open now · closes 3 p.m." and a phone number. It never fails a scan;
if Google is slow, unset or down, the card keeps its static hours.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from datetime import timedelta
from datetime import timezone
import os
import time
from typing import Any, Callable, Optional

import httpx

from wicked_sorted.models import Card
from wicked_sorted.models import Place

API_KEY_VAR = "GOOGLE_MAPS_API_KEY"
SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
# Only these fields are requested, which keeps each lookup to one billed call.
FIELD_MASK = (
    "places.currentOpeningHours,places.nationalPhoneNumber,places.utcOffsetMinutes"
)
TIMEOUT_SECONDS = 2.5
CACHE_SECONDS = 15 * 60
MAX_WORKERS = 6

Fetch = Callable[[str, str], Optional[dict[str, Any]]]
_cache: dict[str, tuple[float, str, str]] = {}


def _fetch(query: str, api_key: str) -> Optional[dict[str, Any]]:
    """Returns the best Google Places match for a text query, or None."""
    response = httpx.post(
        SEARCH_URL,
        json={"textQuery": query, "pageSize": 1},
        headers={"X-Goog-Api-Key": api_key, "X-Goog-FieldMask": FIELD_MASK},
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    places = response.json().get("places") or []
    return places[0] if places else None


def _clock(iso_time: str, offset_minutes: int) -> datetime:
    utc = datetime.fromisoformat(iso_time.replace("Z", "+00:00"))
    return utc.astimezone(timezone(timedelta(minutes=offset_minutes)))


def _time_label(moment: datetime) -> str:
    hour = moment.hour % 12 or 12
    minutes = f":{moment.minute:02d}" if moment.minute else ""
    return f"{hour}{minutes} {'a.m.' if moment.hour < 12 else 'p.m.'}"


def open_status(place: dict[str, Any]) -> str:
    """Words for the place's current state, such as "Open now · closes 3 p.m."."""
    hours = place.get("currentOpeningHours") or {}
    if "openNow" not in hours:
        return ""
    offset = int(place.get("utcOffsetMinutes", -300))
    if hours["openNow"]:
        closes = hours.get("nextCloseTime")
        if not closes:
            return "Open now"
        return f"Open now · closes {_time_label(_clock(closes, offset))}"
    opens = hours.get("nextOpenTime")
    if not opens:
        return "Closed now"
    moment = _clock(opens, offset)
    return f"Closed now · opens {moment:%a} {_time_label(moment)}"


def _lookup(place: Place, api_key: str, fetch: Fetch) -> tuple[str, str]:
    key = f"{place.name}|{place.address}"
    cached = _cache.get(key)
    if cached and cached[0] > time.monotonic():
        return cached[1], cached[2]
    try:
        found = fetch(f"{place.name}, {place.address}", api_key)
    except (httpx.HTTPError, ValueError):
        return "", ""
    status = open_status(found) if found else ""
    phone = str(found.get("nationalPhoneNumber", "")) if found else ""
    _cache[key] = (time.monotonic() + CACHE_SECONDS, status, phone)
    return status, phone


def add_live_hours(cards: list[Card], fetch: Fetch = _fetch) -> list[Card]:
    """Adds open-now status and phone to every place with an address."""
    api_key = os.environ.get(API_KEY_VAR, "")
    places = {
        (p.name, p.address): p
        for c in cards
        for p in c.places
        if p.address and p.live_hours
    }
    if not api_key or not places:
        return cards
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        found = dict(
            zip(
                places,
                pool.map(lambda p: _lookup(p, api_key, fetch), places.values()),
            )
        )
    for card in cards:
        card.places = [_with(p, found.get((p.name, p.address))) for p in card.places]
    return cards


def _with(place: Place, live: Optional[tuple[str, str]]) -> Place:
    if not live:
        return place
    status, phone = live
    return place.model_copy(
        update={"open_status": status, "phone": phone or place.phone}
    )


def clear_cache() -> None:
    """Forgets cached lookups (used by tests)."""
    _cache.clear()
