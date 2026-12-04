from datetime import date

from fastapi.testclient import TestClient
import pytest

from wicked_sorted.api import app as api
from wicked_sorted.skills import pickup_calendar
from wicked_sorted.skills.pickup_calendar import Pickup

client = TestClient(api.app)

# Somerville's own list of 2026 and 2027 holiday dates (trash-holiday-schedule page),
# weekdays only, with a Sunday holiday on the Monday after.
SOMERVILLE_2026 = [
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-20", "2026-05-25",
    "2026-06-19", "2026-09-07", "2026-10-12", "2026-11-11", "2026-11-26",
    "2026-11-27", "2026-12-25",
]  # fmt: skip
SOMERVILLE_2027 = [
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-04-19", "2027-05-31",
    "2027-07-05", "2027-09-06", "2027-10-11", "2027-11-11", "2027-11-25",
    "2027-11-26",
]  # fmt: skip


@pytest.mark.parametrize(
    "year,expected", [(2026, SOMERVILLE_2026), (2027, SOMERVILLE_2027)]
)
def test_holidays_match_somervilles_list(year, expected):
    days = pickup_calendar.ma_holidays(year, ("day_after_thanksgiving",))
    weekdays = sorted(d.isoformat() for d in days if d.weekday() < 5)
    assert weekdays == expected


def test_sunday_holiday_is_observed_monday():
    assert pickup_calendar.ma_holidays(2027)[date(2027, 7, 5)] == "Independence Day"


def test_holiday_moves_rest_of_week():
    # Thanksgiving week 2026: Thursday is the holiday.
    start = date(2026, 11, 23)
    assert pickup_calendar.pickups("wed", start, weeks=1) == [
        Pickup(date(2026, 11, 25))
    ]
    assert pickup_calendar.pickups("thu", start, weeks=1) == [
        Pickup(date(2026, 11, 27), "Thanksgiving")
    ]
    assert pickup_calendar.pickups("fri", start, weeks=1) == [
        Pickup(date(2026, 11, 28), "Thanksgiving")
    ]


def test_monday_holiday_moves_the_whole_week():
    # Christmas 2027 is a Saturday, so no weekday moves that week.
    assert pickup_calendar.pickups("fri", date(2027, 12, 20), weeks=1) == [
        Pickup(date(2027, 12, 24))
    ]
    assert pickup_calendar.pickups("fri", date(2027, 1, 18), weeks=1) == [
        Pickup(date(2027, 1, 23), "Martin Luther King Jr. Day")
    ]


def test_a_year_of_pickups():
    days = pickup_calendar.pickups("tue", date(2026, 12, 4))
    assert len(days) == 52
    assert days[0].day == date(2026, 12, 8)


def test_ics_has_an_event_and_reminder_per_pickup():
    body = pickup_calendar.ics(
        "Milton",
        [Pickup(date(2026, 12, 25)), Pickup(date(2027, 1, 2), "New Year's Day")],
        "https://example.org/holidays",
        date(2026, 12, 4),
    )
    assert body.startswith("BEGIN:VCALENDAR\r\n")
    assert body.count("BEGIN:VEVENT") == 2
    assert body.count("TRIGGER:-PT5H") == 2
    assert "DTSTART;VALUE=DATE:20270102" in body
    assert "SUMMARY:Trash & recycling pickup (1 day late)" in body
    assert "because of New Year's Day." in body


def test_pickup_info_for_a_calendar_town():
    body = client.get("/v1/pickup", params={"town": "Somerville", "day": "thu"}).json()
    assert body["curbside"] is True
    assert body["calendar"] is True
    assert body["official_calendar"].startswith("https://")
    assert len(body["upcoming"]) == 3


def test_pickup_info_for_boston_points_to_the_city():
    body = client.get("/v1/pickup", params={"town": "Boston", "day": "thu"}).json()
    assert body["calendar"] is False
    assert body["upcoming"] == []
    assert "neighborhood" in body["note"]  # holiday delays vary


def test_pickup_info_without_curbside():
    body = client.get("/v1/pickup", params={"town": "Weston"}).json()
    assert body == {
        "curbside": False,
        "calendar": False,
        "official_calendar": "",
        "official_name": "",
        "note": "",
        "upcoming": [],
    }


def test_pickup_ics_download():
    response = client.get("/v1/pickup.ics", params={"town": "Cambridge", "day": "mon"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/calendar")
    assert "cambridge-pickups.ics" in response.headers["content-disposition"]
    assert response.text.count("BEGIN:VEVENT") == 52


def test_pickup_ics_refuses_towns_without_a_calendar():
    assert (
        client.get(
            "/v1/pickup.ics", params={"town": "Boston", "day": "mon"}
        ).status_code
        == 404
    )
    assert (
        client.get(
            "/v1/pickup.ics", params={"town": "Milton", "day": "sun"}
        ).status_code
        == 422
    )


def test_town_outside_the_pilot_has_no_calendar():
    assert pickup_calendar.town_calendar("Worcester") is None
