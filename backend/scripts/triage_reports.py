"""Daily report triage, run by .github/workflows/report-triage.yml.

Reads yesterday's reports for a stage (default dev), asks Claude for rules
fixes and applies them to backend/rules. Writes triage/body.md for the pull
request and prints "changed=true" when a rules file changed.

Usage: python scripts/triage_reports.py [stage]
"""

from datetime import datetime
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

import anthropic
import boto3  # type: ignore[import-untyped]

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from wicked_sorted import report_triage  # noqa: E402

BOSTON = ZoneInfo("America/New_York")


def _reports_table(stage: str):
    dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
    prefix = f"WickedSorted-{stage}-Reports"
    names = dynamodb.meta.client.list_tables()["TableNames"]
    return dynamodb.Table(next(n for n in names if n.startswith(prefix)))


def _scan(table) -> list[dict]:
    items, kwargs = [], {}
    while True:
        page = table.scan(**kwargs)
        items += page["Items"]
        if "LastEvaluatedKey" not in page:
            return items
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def main() -> None:
    """Triages yesterday's reports for one stage."""
    stage = sys.argv[1] if len(sys.argv) > 1 else "dev"
    today = datetime.now(BOSTON).date()
    reports = report_triage.recent(_scan(_reports_table(stage)), today)
    client = anthropic.Anthropic()
    applied, body = report_triage.triage(
        reports, lambda prompt: report_triage.ask_claude(client, prompt)
    )
    out = Path(__file__).resolve().parents[1] / "triage"
    out.mkdir(exist_ok=True)
    (out / "body.md").write_text(body)
    # Only counts go to the log: the repo and its Actions logs are public.
    print(f"{len(reports)} reports, {len(applied)} changes")
    print(f"changed={'true' if applied else 'false'}")


if __name__ == "__main__":
    main()
