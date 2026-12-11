"""Pilot totals: anonymous daily counts of what people do in the app.

Only a day and an event name are stored ("2026-12-10#thumbs_down#recycle"),
with a count. Nothing about the phone, the person, the item or the place.
"""

from datetime import datetime
import os
import time
from typing import Any, Optional, Protocol
from zoneinfo import ZoneInfo

from wicked_sorted.models import Stream

TABLE_VAR = "WS_TOTALS_TABLE"
KEEP_SECONDS = 400 * 24 * 60 * 60
BOSTON = ZoneInfo("America/New_York")

STREAMS = tuple(stream.value for stream in Stream)
# Taps the app reports, by name. Anything else is refused.
ACTIONS = (
    "directions",
    "call",
    "website",
    "find_bin",
    "find_drop_off",
    "book_pickup",
    "email_first",
    "see_dates",
    "add_to_calendar",
    "sell_ebay",
    "sell_facebook",
    "sell_craigslist",
    "write_listing",
)
EVENTS = frozenset(
    [f"thumbs_up#{s}" for s in STREAMS]
    + [f"thumbs_down#{s}" for s in STREAMS]
    + [f"action#{a}" for a in ACTIONS]
)


class TotalsStore(Protocol):
    """Where counts are kept."""

    def add(self, key: str) -> None:
        """Adds one to a count."""

    def all(self) -> dict[str, int]:
        """Returns every count."""


class MemoryTotals:
    """Counts kept in memory, for local runs and tests."""

    def __init__(self) -> None:
        """Starts with no counts."""
        self._counts: dict[str, int] = {}

    def add(self, key: str) -> None:
        """Adds one to a count."""
        self._counts[key] = self._counts.get(key, 0) + 1

    def all(self) -> dict[str, int]:
        """Returns every count."""
        return dict(self._counts)


class DynamoTotals:
    """Counts kept in DynamoDB, one item per day and event; kept about 13 months."""

    def __init__(self, table: Any) -> None:
        """Wraps a boto3 DynamoDB Table resource."""
        self._table = table

    def add(self, key: str) -> None:
        """Adds one to a count."""
        self._table.update_item(
            Key={"pk": key},
            UpdateExpression="ADD #count :one SET #expires = :expires",
            ExpressionAttributeNames={"#count": "count", "#expires": "expires"},
            ExpressionAttributeValues={
                ":one": 1,
                ":expires": int(time.time()) + KEEP_SECONDS,
            },
        )

    def all(self) -> dict[str, int]:  # pragma: no cover - needs AWS
        """Returns every count."""
        counts: dict[str, int] = {}
        kwargs: dict[str, Any] = {}
        while True:
            page = self._table.scan(**kwargs)
            for item in page.get("Items", []):
                counts[item["pk"]] = int(item["count"])
            if "LastEvaluatedKey" not in page:
                return counts
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


_STORES: dict[str, TotalsStore] = {}


def _dynamo_table(name: str) -> Any:  # pragma: no cover - needs AWS
    # pylint: disable-next=import-outside-toplevel
    import boto3  # type: ignore[import-untyped]

    return boto3.resource("dynamodb").Table(name)


def store() -> TotalsStore:
    """Returns the shared store: DynamoDB on AWS, memory elsewhere."""
    if "shared" not in _STORES:
        table = os.environ.get(TABLE_VAR)
        _STORES["shared"] = (
            DynamoTotals(_dynamo_table(table)) if table else MemoryTotals()
        )
    return _STORES["shared"]


def use_store(new_store: Optional[TotalsStore]) -> None:
    """Swaps the store, or resets it with None (used by tests)."""
    _STORES.pop("shared", None)
    if new_store is not None:
        _STORES["shared"] = new_store


def _today() -> str:
    return datetime.now(BOSTON).strftime("%Y-%m-%d")


def count(event: str) -> bool:
    """Counts one event for today. False (and nothing stored) if it isn't known."""
    if event not in EVENTS and event not in ("scan", "search"):
        return False
    store().add(f"{_today()}#{event}")
    return True
