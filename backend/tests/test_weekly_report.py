from collections import Counter
from datetime import date

from wicked_sorted import weekly_report

MONDAY = date(2026, 12, 14)


def test_last_week_is_the_previous_monday_to_sunday():
    assert weekly_report.last_week(MONDAY) == (date(2026, 12, 7), date(2026, 12, 13))
    # Run late, on a Wednesday: still the full week before this one.
    assert weekly_report.last_week(date(2026, 12, 16))[0] == date(2026, 12, 7)


def test_the_email_sums_last_week_and_compares_to_the_week_before():
    totals = {
        "2026-12-07#scan": 10,
        "2026-12-13#scan": 5,
        "2026-12-08#search": 4,
        "2026-12-01#scan": 10,  # the week before
        "2026-12-14#scan": 99,  # this week, not reported yet
        "2026-12-09#thumbs_up#recycle": 3,
        "2026-12-09#thumbs_down#recycle": 1,
        "2026-12-10#action#directions": 6,
        "2026-12-10#action#call": 2,
    }
    reports = [
        {
            "day": "2026-12-09",
            "town": "Boston",
            "item": "winter coat",
            "verdict": "donate",
            "place": "Second Chances",
            "reason": "place_wrong",
            "note": "Bin is gone",
        }
    ]
    subject, body = weekly_report.build(
        "dev", MONDAY, totals, reports, Counter({"coaster": 2})
    )
    assert subject == "Wicked Sorted weekly (dev): 15 scans, 4 searches, 1 reports"
    assert "Dec 07 to Dec 13, 2026" in body
    assert "Mon Dec 07     10         0" in body
    assert "Scans: +50% vs. the week before (10)" in body
    assert "Searches: new this week" in body
    assert "3 up, 1 down: 75% right" in body
    assert "Recycle      3 up    1 down" in body
    assert body.index("Directions") < body.index("Call")
    assert "Boston: winter coat (Donate, Second Chances). A place is closed" in body
    assert '"Bin is gone"' in body
    assert "coaster" in body


def test_a_quiet_week_still_sends_a_short_email():
    subject, body = weekly_report.build("prod", MONDAY, {}, [], Counter())
    assert subject.endswith("0 scans, 0 searches, 0 reports")
    for line in (
        "No ratings this week.",
        "No taps this week.",
        "No reports this week.",
    ):
        assert line in body
    assert "Scans: none either week" in body


def test_missing_words_are_read_from_log_lines():
    missing = '{"event": "missing_rule", "text": "coaster"}'
    lines = [
        f"[INFO]\t2026-12-08T10:00:00Z\tabc\t{missing}",
        f"[INFO]\t2026-12-08T10:00:01Z\tabd\t{missing}",
        '[INFO]\t2026-12-08T10:00:02Z\tabe\t{"event": "match", "text": "bomber"}',
        "[INFO]\tnot json {oops",
        "START RequestId: abc",
    ]
    assert weekly_report.missing_words(lines) == Counter({"coaster": 2})
