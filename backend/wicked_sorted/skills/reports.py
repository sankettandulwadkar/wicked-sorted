"""Reports: "this answer is wrong" and "this place is closed or wrong".

A report keeps what was shown (town, item, verdict, rule, place), the reason
picked and an optional short note. Nothing about the phone or the person.
Reports are deleted after 90 days; the daily report triage reads them first.
"""

from datetime import datetime
import os
import time
from typing import Any, Literal, Optional, Protocol
import uuid
from zoneinfo import ZoneInfo

from pydantic import BaseModel
from pydantic import Field

TABLE_VAR = "WS_REPORTS_TABLE"
KEEP_SECONDS = 90 * 24 * 60 * 60
BOSTON = ZoneInfo("America/New_York")

Reason = Literal["wrong_bin", "place_wrong", "other"]


class Report(BaseModel):
    """One report, as the app sends it."""

    town: str = Field(min_length=1, max_length=60)
    item: str = Field(min_length=1, max_length=120)
    verdict: str = Field(max_length=30)
    rule_ids: list[str] = Field(default_factory=list, max_length=5)
    place: str = Field(default="", max_length=120)
    address: str = Field(default="", max_length=200)
    reason: Reason
    note: str = Field(default="", max_length=300)


class ReportStore(Protocol):
    """Where reports are kept."""

    def save(self, report: dict[str, Any]) -> None:
        """Keeps one report."""


class MemoryReports:
    """Reports kept in memory, for local runs and tests."""

    def __init__(self) -> None:
        """Starts with no reports."""
        self.saved: list[dict[str, Any]] = []

    def save(self, report: dict[str, Any]) -> None:
        """Keeps one report."""
        self.saved.append(report)


class DynamoReports:
    """Reports kept in DynamoDB; deleted after 90 days through the table's TTL."""

    def __init__(self, table: Any) -> None:
        """Wraps a boto3 DynamoDB Table resource."""
        self._table = table

    def save(self, report: dict[str, Any]) -> None:
        """Keeps one report."""
        self._table.put_item(Item=report)


_STORES: dict[str, ReportStore] = {}


def _dynamo_table(name: str) -> Any:  # pragma: no cover - needs AWS
    # pylint: disable-next=import-outside-toplevel
    import boto3  # type: ignore[import-untyped]

    return boto3.resource("dynamodb").Table(name)


def store() -> ReportStore:
    """Returns the shared store: DynamoDB on AWS, memory elsewhere."""
    if "shared" not in _STORES:
        table = os.environ.get(TABLE_VAR)
        _STORES["shared"] = (
            DynamoReports(_dynamo_table(table)) if table else MemoryReports()
        )
    return _STORES["shared"]


def use_store(new_store: Optional[ReportStore]) -> None:
    """Swaps the store, or resets it with None (used by tests)."""
    _STORES.pop("shared", None)
    if new_store is not None:
        _STORES["shared"] = new_store


def save(report: Report) -> None:
    """Keeps a report with today's date and a random ID; no caller details."""
    store().save(
        {
            "id": uuid.uuid4().hex,
            "day": datetime.now(BOSTON).strftime("%Y-%m-%d"),
            "expires": int(time.time()) + KEEP_SECONDS,
            **report.model_dump(),
            "note": " ".join(report.note.split()),
        }
    )
