from wicked_sorted.skills import donation_list
from wicked_sorted.skills import rules_pack

TEXTILES = "ma.dropoff.textiles"


def test_town_orgs_come_first():
    names = [p.name for p in donation_list.orgs_for(TEXTILES, "Watertown")]
    assert names[0] == "Sister Thrift"
    assert len(names) <= donation_list.MAX_ORGS


def test_somerville_textiles():
    names = [p.name for p in donation_list.orgs_for(TEXTILES, "Somerville")]
    assert names[0] == "Second Chances"
    assert all(
        p.website.startswith("https://")
        for p in donation_list.orgs_for(TEXTILES, "Somerville")
    )


def test_unaccepted_category_has_no_orgs():
    assert donation_list.orgs_for("ma.recycle.paper", "Somerville") == []


def test_every_accepted_rule_id_exists():
    rule_ids = {
        c["rule_id"] for c in rules_pack.load_state_pack()["categories"].values()
    }
    for org in donation_list.organizations():
        for rule_id in org.accepts:
            assert rule_id in rule_ids, (org.id, rule_id)


def test_org_with_dropoff_site_gets_directions():
    from wicked_sorted.skills import donation_list

    place = donation_list.orgs_for("ma.bulky.white_goods", "boston")[0]
    assert place.name == "Boston Building Resources"
    assert place.hours.startswith("Donation drop-off Tue and Sat")
    assert place.directions_url.endswith("100+Terrace+St%2C+Boston%2C+MA+02120")


def test_every_org_address_has_hours():
    from wicked_sorted.skills import donation_list

    for org in donation_list.organizations():
        if org.address:
            assert org.hours and org.source.startswith("https://")
