"""Adds map positions (lat, lng) to every place in the rules pack that has an address.

The app uses them to sort places by distance on the phone, so a person's
location never leaves their phone. Run it after adding or changing an address:

    AWS_PROFILE=wicked-sorted python scripts/locate_places.py

It reads the Google Maps key from GOOGLE_MAPS_API_KEY, or from the dev secret.
"""

import json
import os
from pathlib import Path
from typing import Any, Optional

import boto3  # type: ignore[import-untyped]
import httpx

RULES = Path(__file__).resolve().parent.parent / "rules" / "ma"
SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"


def _api_key() -> str:
    key = os.environ.get("GOOGLE_MAPS_API_KEY")
    if key:
        return key
    secrets = boto3.client("secretsmanager", region_name="us-east-2")
    raw = secrets.get_secret_value(SecretId="wicked-sorted/dev")["SecretString"]
    return str(json.loads(raw)["GOOGLE_MAPS_API_KEY"])


def _locate(query: str, key: str) -> Optional[dict[str, float]]:
    response = httpx.post(
        SEARCH_URL,
        json={"textQuery": query, "pageSize": 1},
        headers={"X-Goog-Api-Key": key, "X-Goog-FieldMask": "places.location"},
        timeout=10,
    )
    response.raise_for_status()
    places = response.json().get("places") or []
    if not places:
        return None
    spot = places[0]["location"]
    return {"lat": round(spot["latitude"], 5), "lng": round(spot["longitude"], 5)}


def _fill(places: list[dict[str, Any]], key: str) -> None:
    for place in places:
        _fill(place.get("locations", []), key)  # A network of bins: one per spot.
        if not place.get("address"):
            continue
        name = place.get("name")
        query = f"{name}, {place['address']}" if name else place["address"]
        spot = _locate(query, key)
        if spot:
            place.update(spot)
            print(f"{name or place['address']}: {spot['lat']}, {spot['lng']}")
        else:
            print(f"{name or place['address']}: not found")


def _rewrite(path: Path, update: Any) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    update(data)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf-8")


def main() -> None:
    """Fills in lat and lng for donation organizations and town drop-off sites."""
    key = _api_key()
    _rewrite(RULES / "donation_orgs.json", lambda d: _fill(d["organizations"], key))
    for town in sorted((RULES / "towns").glob("*.json")):
        _rewrite(town, lambda d: _fill(d.get("dropoff_sites", []), key))


if __name__ == "__main__":
    main()
