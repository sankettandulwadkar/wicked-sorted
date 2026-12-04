"""Pickup calendar: a year of pickup days, moved for holidays, as an .ics file.

The person picks their pickup weekday; nothing about them is stored. Holidays are
the Massachusetts legal holidays (M.G.L. c. 4, § 7) worked out by rule, so the
calendar never runs out, plus any extra days a town lists. A holiday on a Sunday
is observed on Monday, as state law says. Towns with a "rest_of_week" rule move
that day's pickup and the rest of the week's one day later; Friday's moves to
Saturday.
"""

from datetime import date
from datetime import timedelta
from typing import Any, NamedTuple, Optional

from wicked_sorted.skills import rules_pack

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri"]
WEEKS = 52
# A reminder at 7 p.m. the evening before (spec: default reminder time).
REMINDER = "-PT5H"


class Pickup(NamedTuple):
    """One pickup day, and the holiday that moved it, if any."""

    day: date
    moved_for: str = ""


def _nth_weekday(year: int, month: int, weekday: int, nth: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (nth - 1))


def _last_weekday(year: int, month: int, weekday: int) -> date:
    following = date(year + (month == 12), month % 12 + 1, 1)
    last = following - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def ma_holidays(year: int, extras: tuple[str, ...] = ()) -> dict[date, str]:
    """Massachusetts legal holidays for a year, on the day they're observed."""
    mon, thu = 0, 3
    thanksgiving = _nth_weekday(year, 11, thu, 4)
    days = {
        date(year, 1, 1): "New Year's Day",
        _nth_weekday(year, 1, mon, 3): "Martin Luther King Jr. Day",
        _nth_weekday(year, 2, mon, 3): "Presidents' Day",
        _nth_weekday(year, 4, mon, 3): "Patriots' Day",
        _last_weekday(year, 5, mon): "Memorial Day",
        date(year, 6, 19): "Juneteenth",
        date(year, 7, 4): "Independence Day",
        _nth_weekday(year, 9, mon, 1): "Labor Day",
        _nth_weekday(year, 10, mon, 2): "Indigenous Peoples' Day",
        date(year, 11, 11): "Veterans Day",
        thanksgiving: "Thanksgiving",
        date(year, 12, 25): "Christmas",
    }
    if "day_after_thanksgiving" in extras:
        days[thanksgiving + timedelta(days=1)] = "the day after Thanksgiving"
    sunday = 6
    return {
        (day + timedelta(days=1) if day.weekday() == sunday else day): name
        for day, name in days.items()
    }


def _holiday_before(day: date, holidays: dict[date, str]) -> str:
    """The first holiday from Monday of this week through this day, if any."""
    monday = day - timedelta(days=day.weekday())
    for offset in range(day.weekday() + 1):
        name = holidays.get(monday + timedelta(days=offset))
        if name:
            return name
    return ""


def pickups(
    weekday: str, start: date, extras: tuple[str, ...] = (), weeks: int = WEEKS
) -> list[Pickup]:
    """The next pickups from start, a day late if a holiday came first that week."""
    target = WEEKDAYS.index(weekday)
    first = start + timedelta(days=(target - start.weekday()) % 7)
    holidays: dict[date, str] = {}
    for year in range(first.year, first.year + 3):
        holidays.update(ma_holidays(year, extras))
    result = []
    for week in range(weeks):
        day = first + timedelta(weeks=week)
        holiday = _holiday_before(day, holidays)
        result.append(
            Pickup(day + timedelta(days=1), holiday) if holiday else Pickup(day)
        )
    return result


def town_calendar(town: str) -> Optional[dict[str, Any]]:
    """The town's pickup_calendar block, or None for towns without curbside pickup."""
    overlay = rules_pack.load_town_overlay(town)
    if overlay is None:
        return None
    block: Optional[dict[str, Any]] = overlay.get("pickup_calendar")
    return block


def _escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def _event(town_name: str, pickup: Pickup, link: str, stamp: str) -> list[str]:
    day = pickup.day.strftime("%Y%m%d")
    following = (pickup.day + timedelta(days=1)).strftime("%Y%m%d")
    summary = "Trash & recycling pickup"
    note = f"{town_name} pickup."
    if pickup.moved_for:
        summary += " (1 day late)"
        note = f"One day late this week because of {pickup.moved_for}."
    note += f" Weather can also delay pickup: {link}"
    return [
        "BEGIN:VEVENT",
        f"UID:{day}-{town_name.lower()}@wickedsorted",
        f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{day}",
        f"DTEND;VALUE=DATE:{following}",
        f"SUMMARY:{_escape(summary)}",
        f"DESCRIPTION:{_escape(note)}",
        "TRANSP:TRANSPARENT",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{_escape(summary)} tomorrow",
        f"TRIGGER:{REMINDER}",
        "END:VALARM",
        "END:VEVENT",
    ]


def ics(town_name: str, days: list[Pickup], link: str, today: date) -> str:
    """An iCalendar file with one all-day event and a reminder per pickup."""
    stamp = today.strftime("%Y%m%dT000000Z")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Wicked Sorted//Pickups//EN",
        "CALSCALE:GREGORIAN",
        f"X-WR-CALNAME:{_escape(town_name)} pickups",
    ]
    for pickup in days:
        lines += _event(town_name, pickup, link, stamp)
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
