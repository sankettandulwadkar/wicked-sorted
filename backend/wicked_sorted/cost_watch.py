"""Cost watcher: a daily email only when spending needs a look.

Reads the API's "request_cost" log lines since the 1st of the month and AWS's
month-to-date bill. Emails wickedsorted@gmail.com (through the weekly email's
SNS topic) when, yesterday, a photo scan cost over $0.05, or when this month's
spend reaches 80% of the $50 cap or is on pace to pass it. Otherwise it stays
quiet. Google Maps isn't counted here: its free monthly credit covers the
pilot, and its own budget alert is set in the Google Cloud console.
"""

import calendar
from datetime import date
from datetime import datetime
from datetime import timedelta
import json
import os
from typing import Any, Iterable, Optional
from zoneinfo import ZoneInfo

BOSTON = ZoneInfo("America/New_York")
SCAN_PATH = "/v1/sort/photo"
SCAN_LIMIT = 0.05
MONTHLY_CAP = 50.0
WARN_SHARE = 0.8


def costs(events: Iterable[tuple[int, str]]) -> list[dict[str, Any]]:
    """The request_cost entries in (time in ms, log line) pairs, with "time" set."""
    found = []
    for millis, line in events:
        start = line.find("{")
        try:
            entry = json.loads(line[start:]) if start >= 0 else None
        except ValueError:
            continue
        if isinstance(entry, dict) and entry.get("event") == "request_cost":
            found.append({**entry, "time": millis / 1000})
    return found


def _midnight(day: date) -> float:
    return datetime.combine(day, datetime.min.time(), BOSTON).timestamp()


def check(
    entries: list[dict[str, Any]], aws_month: Optional[float], today: date
) -> Optional[tuple[str, str]]:
    """Returns (subject, body) when something needs a look, else None.

    "This month" is yesterday's month, so the check on the 1st covers the
    whole month that just ended.
    """
    yesterday = today - timedelta(days=1)
    month_start = yesterday.replace(day=1)
    month = [e for e in entries if e["time"] >= _midnight(month_start)]
    scans = [
        e["cost"]
        for e in month
        if e.get("path") == SCAN_PATH
        and _midnight(yesterday) <= e["time"] < _midnight(today)
    ]
    pricey = [c for c in scans if c > SCAN_LIMIT]
    claude = sum(e["cost"] for e in month)
    spent = claude + (aws_month or 0.0)
    days = calendar.monthrange(month_start.year, month_start.month)[1]
    pace = spent / yesterday.day * days
    problems = []
    if pricey:
        problems.append(
            f"{len(pricey)} of {len(scans)} photo scans yesterday cost over "
            f"${SCAN_LIMIT:.2f} (the most: ${max(pricey):.3f})."
        )
    if spent >= WARN_SHARE * MONTHLY_CAP:
        problems.append(
            f"This month's spend is ${spent:.2f}, over "
            f"{WARN_SHARE:.0%} of the ${MONTHLY_CAP:.0f} cap."
        )
    elif pace > MONTHLY_CAP:
        problems.append(
            f"At this pace the month ends near ${pace:.2f}, "
            f"over the ${MONTHLY_CAP:.0f} cap."
        )
    if not problems:
        return None
    return "Wicked Sorted cost check: " + problems[0].split(" (")[0], _body(
        problems, scans, claude, aws_month
    )


def _body(
    problems: list[str], scans: list[float], claude: float, aws_month: Optional[float]
) -> str:
    average = sum(scans) / len(scans) if scans else 0.0
    aws = "unknown" if aws_month is None else f"${aws_month:.2f}"
    return "\n".join(
        [
            "Something in Wicked Sorted's spending needs a look:",
            "",
            *[f"- {p}" for p in problems],
            "",
            f"Yesterday: {len(scans)} photo scans, average ${average:.3f} each.",
            f"This month so far: Claude ${claude:.2f}, AWS {aws}.",
            "Google Maps isn't counted here; check its budget in Google Cloud.",
        ]
    )


def _log_events(
    logs: Any, group: str, since: float
) -> list[tuple[int, str]]:  # pragma: no cover
    kwargs: dict[str, Any] = {
        "logGroupName": group,
        "filterPattern": '"request_cost"',
        "startTime": int(since * 1000),
    }
    events: list[tuple[int, str]] = []
    while True:
        page = logs.filter_log_events(**kwargs)
        events += [(e["timestamp"], e["message"]) for e in page.get("events", [])]
        if "nextToken" not in page:
            return events
        kwargs["nextToken"] = page["nextToken"]


def _aws_month(ce: Any, today: date) -> Optional[float]:  # pragma: no cover
    month_start = (today - timedelta(days=1)).replace(day=1)
    try:
        result = ce.get_cost_and_usage(
            TimePeriod={"Start": month_start.isoformat(), "End": today.isoformat()},
            Granularity="MONTHLY",
            Metrics=["UnblendedCost"],
        )
        return float(result["ResultsByTime"][0]["Total"]["UnblendedCost"]["Amount"])
    except Exception:  # pylint: disable=broad-exception-caught
        return None


def handler(
    _event: Optional[dict[str, Any]] = None, _context: Any = None
) -> str:  # pragma: no cover
    """Lambda entry point: checks spending and emails only if it needs a look."""
    import boto3  # type: ignore[import-untyped]  # pylint: disable=C0415

    today = datetime.now(BOSTON).date()
    month_start = (today - timedelta(days=1)).replace(day=1)
    entries = costs(
        _log_events(
            boto3.client("logs"),
            os.environ["WS_API_LOG_GROUP"],
            _midnight(month_start),
        )
    )
    found = check(
        entries, _aws_month(boto3.client("ce", region_name="us-east-1"), today), today
    )
    if found is None:
        return "quiet"
    subject, body = found
    boto3.client("sns").publish(
        TopicArn=os.environ["WS_WEEKLY_TOPIC"], Subject=subject, Message=body
    )
    return subject
