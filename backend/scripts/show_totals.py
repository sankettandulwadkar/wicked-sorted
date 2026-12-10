"""Prints the pilot totals: scans, searches, thumbs and taps, by day.

Run with the wicked-sorted AWS profile:
    AWS_PROFILE=wicked-sorted python scripts/show_totals.py dev
"""

from collections import defaultdict
from pathlib import Path
import sys

import boto3  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# pylint: disable=wrong-import-position
from wicked_sorted.skills.pilot_totals import DynamoTotals  # noqa: E402


def _table_name(stage: str) -> str:
    functions = boto3.client("lambda", region_name="us-east-1").list_functions()
    for function in functions["Functions"]:
        if function["FunctionName"].startswith(f"WickedSorted-{stage}-ApiFunction"):
            return str(function["Environment"]["Variables"]["WS_TOTALS_TABLE"])
    raise SystemExit(f"No WickedSorted-{stage} API function found.")


def main(stage: str) -> None:
    """Prints one line per day, then the totals for every event."""
    table = boto3.resource("dynamodb", region_name="us-east-1").Table(
        _table_name(stage)
    )
    by_day: dict[str, dict[str, int]] = defaultdict(dict)
    for key, count in DynamoTotals(table).all().items():
        day, event = key.split("#", 1)
        by_day[day][event] = count
    overall: dict[str, int] = defaultdict(int)
    for day in sorted(by_day):
        events = by_day[day]
        scans, searches = events.get("scan", 0), events.get("search", 0)
        print(f"{day}  scans {scans:>4}  searches {searches:>4}")
        for event, count in events.items():
            overall[event] += count
    print("\nAll days")
    for event in sorted(overall):
        print(f"  {event:<32} {overall[event]:>6}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
