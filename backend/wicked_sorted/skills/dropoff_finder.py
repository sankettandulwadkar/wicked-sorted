"""Drop-off finder: town sites that take hard-to-recycle items.

Sites live in each town overlay (from MassDEP Beyond the Bin and town pages).
"""

from urllib.parse import quote_plus

from wicked_sorted.models import Place
from wicked_sorted.skills import rules_pack

MAX_SITES = 3
_MAPS_DIRECTIONS = "https://www.google.com/maps/dir/?api=1&destination="


def directions_url(address: str) -> str:
    """Returns a standard Google Maps directions link (no API cost)."""
    return _MAPS_DIRECTIONS + quote_plus(address) if address else ""


def sites_for(rule_id: str, town: str) -> list[Place]:
    """Returns up to three sites in the town that accept the item's rule ID."""
    overlay = rules_pack.load_town_overlay(town)
    if overlay is None:
        return []
    sites = [s for s in overlay.get("dropoff_sites", []) if rule_id in s["accepts"]]
    return [
        Place(
            name=s["name"],
            note=s.get("note", ""),
            website=s.get("website", ""),
            address=s.get("address", ""),
            hours=s.get("hours", ""),
            directions_url=directions_url(s.get("address", "")),
            lat=s.get("lat"),
            lng=s.get("lng"),
        )
        for s in sites[:MAX_SITES]
    ]
