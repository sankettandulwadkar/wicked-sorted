"""Weekly pilot email: last week's usage, ratings, taps and reports.

Runs every Monday at 8 a.m. Boston time (an EventBridge schedule) and covers
the previous Monday to Sunday. It reads only the anonymous totals, the reports
and the "no rule yet" words in the API log, and publishes plain text to an SNS
topic that emails wickedsorted@gmail.com.
"""

from collections import Counter
from datetime import date
from datetime import datetime
from datetime import timedelta
import json
import os
from typing import Any, Iterable, Optional
from zoneinfo import ZoneInfo

BOSTON = ZoneInfo("America/New_York")
MATCH_CHECK_URL = (
    "https://github.com/sankettandulwadkar/wicked-sorted/actions/workflows/"
    "match-check.yml"
)
VERDICT_NAMES = {
    "donate": "Donate",
    "recycle": "Recycle",
    "special_dropoff": "Drop-off",
    "trash": "Trash",
    "not_sure": "Not sure",
}
ACTION_NAMES = {
    "directions": "Directions",
    "call": "Call",
    "website": "Place website",
    "find_bin": "Find a bin",
    "find_drop_off": "Find a drop-off",
    "book_pickup": "Book a pickup",
    "email_first": "Email photos first",
    "see_dates": "See dates",
    "add_to_calendar": "Add pickups to calendar",
    "sell_ebay": "Sell: eBay sold prices",
    "sell_facebook": "Sell: Facebook Marketplace",
    "sell_craigslist": "Sell: Craigslist",
    "write_listing": "Sell: wrote a listing",
}
REASON_NAMES = {
    "wrong_bin": "Wrong place to put it",
    "place_wrong": "A place is closed or wrong",
    "other": "Something else",
}


def last_week(today: date) -> tuple[date, date]:
    """The Monday and Sunday of the week before today's week."""
    monday = today - timedelta(days=today.weekday() + 7)
    return monday, monday + timedelta(days=6)


def _days(start: date) -> list[str]:
    return [(start + timedelta(days=n)).isoformat() for n in range(7)]


def _week_counts(totals: dict[str, int], start: date) -> Counter[str]:
    days = set(_days(start))
    counts: Counter[str] = Counter()
    for key, count in totals.items():
        day, _, event = key.partition("#")
        if day in days:
            counts[event] += count
    return counts


def _change(now: int, before: int) -> str:
    if before == 0:
        return "new this week" if now else "none either week"
    percent = round((now - before) * 100 / before)
    return f"{'+' if percent >= 0 else ''}{percent}% vs. the week before ({before})"


def _usage(totals: dict[str, int], start: date) -> list[str]:
    lines = ["USAGE", "Day         Scans  Searches"]
    for day in _days(start):
        scans = totals.get(f"{day}#scan", 0)
        searches = totals.get(f"{day}#search", 0)
        label = date.fromisoformat(day).strftime("%a %b %d")
        lines.append(f"{label:<11} {scans:>5}  {searches:>8}")
    week = _week_counts(totals, start)
    before = _week_counts(totals, start - timedelta(days=7))
    lines += [
        f"Week        {week['scan']:>5}  {week['search']:>8}",
        "",
        f"Scans: {_change(week['scan'], before['scan'])}",
        f"Searches: {_change(week['search'], before['search'])}",
    ]
    return lines


def _ratings(week: Counter[str]) -> list[str]:
    up = sum(c for e, c in week.items() if e.startswith("thumbs_up#"))
    down = sum(c for e, c in week.items() if e.startswith("thumbs_down#"))
    lines = ["WAS THIS RIGHT?"]
    if not up + down:
        return lines + ["No ratings this week."]
    lines.append(f"{up} up, {down} down: {round(up * 100 / (up + down))}% right")
    for verdict, name in VERDICT_NAMES.items():
        v_up, v_down = week[f"thumbs_up#{verdict}"], week[f"thumbs_down#{verdict}"]
        if v_up or v_down:
            lines.append(f"  {name:<10} {v_up:>3} up  {v_down:>3} down")
    return lines


def _actions(week: Counter[str]) -> list[str]:
    taps = [(name, week[f"action#{action}"]) for action, name in ACTION_NAMES.items()]
    taps = sorted([t for t in taps if t[1]], key=lambda t: -t[1])
    lines = ["WHAT PEOPLE TAPPED"]
    if not taps:
        return lines + ["No taps this week."]
    return lines + [f"  {name:<24} {count:>4}" for name, count in taps]


def _reports(reports: list[dict[str, Any]]) -> list[str]:
    lines = [f"REPORTS ({len(reports)})"]
    if not reports:
        return lines + ["No reports this week."]
    for report in sorted(reports, key=lambda r: (r.get("day", ""), r.get("town", ""))):
        verdict = VERDICT_NAMES.get(
            report.get("verdict", ""), report.get("verdict", "")
        )
        reason = REASON_NAMES.get(report.get("reason", ""), report.get("reason", ""))
        place = f", {report['place']}" if report.get("place") else ""
        lines.append(
            f"- {report.get('day', '')} {report.get('town', '')}: "
            f"{report.get('item', '')} ({verdict}{place}). {reason}."
        )
        if report.get("note"):
            lines.append(f'    "{report["note"]}"')
    return lines


def _missing(words: Counter[str]) -> list[str]:
    lines = ["NO RULE YET (words people confirmed that we can't sort)"]
    if not words:
        return lines + ["None this week."]
    return lines + [f"  {word:<30} {count:>3}" for word, count in words.most_common(15)]


def _count(number: int, noun: str) -> str:
    plural = noun + ("es" if noun.endswith("ch") else "s")
    return f"{number} {noun if number == 1 else plural}"


def build(
    stage: str,
    today: date,
    totals: dict[str, int],
    reports: list[dict[str, Any]],
    missing: Counter[str],
) -> tuple[str, str]:
    """Returns the email's subject and plain-text body."""
    start, end = last_week(today)
    week = _week_counts(totals, start)
    span = f"{start:%b %d} to {end:%b %d, %Y}"
    subject = (
        f"Wicked Sorted weekly ({stage}): {_count(week['scan'], 'scan')}, "
        f"{_count(week['search'], 'search')}, {_count(len(reports), 'report')}"
    )
    sections = [
        [f"Wicked Sorted, week of {span} ({stage})"],
        _usage(totals, start),
        _ratings(week),
        _actions(week),
        _reports(reports),
        _missing(missing),
        [f"Weekly match check: {MATCH_CHECK_URL}"],
        [
            "Everything here is anonymous: daily counts, report contents and item "
            "words. Nothing identifies a person or a phone."
        ],
    ]
    return subject[:100], "\n\n".join("\n".join(s) for s in sections) + "\n"


def missing_words(messages: Iterable[str]) -> Counter[str]:
    """Counts the "missing_rule" words in API log lines."""
    words: Counter[str] = Counter()
    for message in messages:
        start = message.find("{")
        if start < 0:
            continue
        try:
            entry = json.loads(message[start:])
        except ValueError:
            continue
        if isinstance(entry, dict) and entry.get("event") == "missing_rule":
            words[str(entry.get("text", ""))] += 1
    return words


def _scan(table: Any, **kwargs: Any) -> list[dict[str, Any]]:  # pragma: no cover
    items: list[dict[str, Any]] = []
    while True:
        page = table.scan(**kwargs)
        items += page.get("Items", [])
        if "LastEvaluatedKey" not in page:
            return items
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def _log_lines(logs: Any, group: str, start: date) -> list[str]:  # pragma: no cover
    begin = datetime.combine(start, datetime.min.time(), BOSTON)
    kwargs: dict[str, Any] = {
        "logGroupName": group,
        "filterPattern": '"missing_rule"',
        "startTime": int(begin.timestamp() * 1000),
        "endTime": int((begin + timedelta(days=7)).timestamp() * 1000),
    }
    lines: list[str] = []
    while True:
        page = logs.filter_log_events(**kwargs)
        lines += [e["message"] for e in page.get("events", [])]
        if "nextToken" not in page:
            return lines
        kwargs["nextToken"] = page["nextToken"]


def handler(
    _event: Optional[dict[str, Any]] = None, _context: Any = None
) -> str:  # pragma: no cover
    """Lambda entry point: builds last week's email and publishes it."""
    # pylint: disable=import-outside-toplevel
    import boto3  # type: ignore[import-untyped]
    from boto3.dynamodb.conditions import Attr  # type: ignore[import-untyped]

    # pylint: enable=import-outside-toplevel

    today = datetime.now(BOSTON).date()
    start, end = last_week(today)
    dynamo = boto3.resource("dynamodb")
    totals = {
        item["pk"]: int(item["count"])
        for item in _scan(dynamo.Table(os.environ["WS_TOTALS_TABLE"]))
    }
    reports = _scan(
        dynamo.Table(os.environ["WS_REPORTS_TABLE"]),
        FilterExpression=Attr("day").between(start.isoformat(), end.isoformat()),
    )
    missing = missing_words(
        _log_lines(boto3.client("logs"), os.environ["WS_API_LOG_GROUP"], start)
    )
    subject, body = build(
        os.environ.get("WS_STAGE", "dev"), today, totals, reports, missing
    )
    boto3.client("sns").publish(
        TopicArn=os.environ["WS_WEEKLY_TOPIC"], Subject=subject, Message=body
    )
    return subject
