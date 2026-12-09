"""Every place we suggest gives people somewhere to go next."""

import glob
import json

from wicked_sorted.skills import donation_list
from wicked_sorted.skills import rules_pack


def _has_next_step(place: dict) -> bool:
    return bool(place.get("address")) or bool(
        place.get("action_label") and place.get("action_url")
    )


def test_every_donation_org_has_an_address_or_a_next_step():
    missing = [
        o.id
        for o in donation_list.organizations()
        if not _has_next_step(o.model_dump())
    ]
    assert not missing, f"No address or next-step link: {missing}"


def test_every_dropoff_site_has_an_address_or_a_next_step():
    missing = []
    for path in glob.glob(str(rules_pack.RULES_DIR / "towns" / "*.json")):
        with open(path, encoding="utf-8") as handle:
            sites = json.load(handle).get("dropoff_sites", [])
        for site in sites:
            spots = site.get("locations", [site])
            if not all(_has_next_step({**site, **spot}) for spot in spots):
                missing.append(site["name"])
    assert not missing, f"No address or next-step link: {missing}"


def test_bin_networks_point_to_their_bin_map():
    place = next(
        p
        for p in donation_list.orgs_for("ma.dropoff.textiles", "Boston")
        if p.name == "Second Chances"
    )
    assert not place.directions_url
    assert place.action_label == "Find a bin"
    assert place.action_url.startswith("https://secondchances.org/")
