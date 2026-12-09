"""Drop-off finder: town sites that take hard-to-recycle items.

Sites live in each town overlay (from MassDEP Beyond the Bin and town pages).
"""

from typing import Any
from urllib.parse import quote_plus

from wicked_sorted.models import Place
from wicked_sorted.skills import rules_pack

MAX_SITES = 3
_MAPS_DIRECTIONS = "https://www.google.com/maps/dir/?api=1&destination="


def directions_url(address: str) -> str:
    """Returns a standard Google Maps directions link (no API cost)."""
    return _MAPS_DIRECTIONS + quote_plus(address) if address else ""


def _place(site: dict[str, Any], spot: dict[str, Any], is_bin: bool) -> Place:
    where = spot.get("where", "")
    note = " ".join(
        n for n in (f"{where}." if where else "", site.get("note", "")) if n
    )
    return Place(
        name=site["name"],
        note=note,
        website=site.get("website", ""),
        address=spot.get("address", ""),
        hours=site.get("hours", ""),
        directions_url=directions_url(spot.get("address", "")),
        action_label=site.get("action_label", ""),
        action_url=site.get("action_url", ""),
        lat=spot.get("lat"),
        lng=spot.get("lng"),
        live_hours=not is_bin,
    )


def sites_for(rule_id: str, town: str) -> list[Place]:
    """Returns the town's sites that accept the item's rule ID.

    A site with "locations" is a network of bins: each bin becomes its own place,
    so the phone can show the closest ones. Other sites are capped at three.
    """
    overlay = rules_pack.load_town_overlay(town)
    if overlay is None:
        return []
    places: list[Place] = []
    sites = [s for s in overlay.get("dropoff_sites", []) if rule_id in s["accepts"]]
    for site in sites:
        if "locations" in site:
            places += [_place(site, spot, True) for spot in site["locations"]]
        else:
            places.append(_place(site, site, False))
    singles = [p for p in places if p.live_hours]
    return [p for p in places if not p.live_hours] + singles[:MAX_SITES]
