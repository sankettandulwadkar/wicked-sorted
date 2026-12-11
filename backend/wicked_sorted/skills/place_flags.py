"""Places that people say are closed or wrong.

When two different phones report the same place, cards show "Reported closed,
check before going" on it. Each place keeps only short fingerprints of the
reporting phones, made with the place itself as a salt, so the same phone looks
different at every place and can't be followed from one to another. Nothing
else about the phone is kept, and a place's flag is deleted 90 days after its
last report.
"""

import hashlib
import os
import time
from typing import Any, Iterable, Optional, Protocol

TABLE_VAR = "WS_PLACE_FLAGS_TABLE"
KEEP_SECONDS = 90 * 24 * 60 * 60
REPORTS_TO_FLAG = 2


def key(town: str, name: str, address: str) -> str:
    """The place's key: town, name and address, ignoring case and spacing."""
    parts = (town, name, address)
    return "#".join(" ".join(part.lower().split()) for part in parts)


def fingerprint(place_key: str, install_id: str) -> str:
    """A short one-way fingerprint of the phone that only means something here."""
    return hashlib.sha256(f"{place_key}|{install_id}".encode()).hexdigest()[:16]


class FlagStore(Protocol):
    """Where the reporting phones' fingerprints are kept, per place."""

    def add(self, place_key: str, reporter: str) -> None:
        """Adds one reporter to a place."""

    def counts(self, place_keys: Iterable[str]) -> dict[str, int]:
        """How many different phones reported each place."""


class MemoryFlags:
    """Flags kept in memory, for local runs and tests."""

    def __init__(self) -> None:
        """Starts with no flags."""
        self.reporters: dict[str, set[str]] = {}

    def add(self, place_key: str, reporter: str) -> None:
        """Adds one reporter to a place."""
        self.reporters.setdefault(place_key, set()).add(reporter)

    def counts(self, place_keys: Iterable[str]) -> dict[str, int]:
        """How many different phones reported each place."""
        return {k: len(self.reporters[k]) for k in place_keys if k in self.reporters}


class DynamoFlags:
    """Flags kept in DynamoDB; a place expires 90 days after its last report."""

    def __init__(self, table: Any) -> None:
        """Wraps a boto3 DynamoDB Table resource."""
        self._table = table

    def add(self, place_key: str, reporter: str) -> None:
        """Adds one reporter to a place and pushes its expiry back."""
        self._table.update_item(
            Key={"pk": place_key},
            UpdateExpression="ADD reporters :r SET expires = :e",
            ExpressionAttributeValues={
                ":r": {reporter},
                ":e": int(time.time()) + KEEP_SECONDS,
            },
        )

    def counts(self, place_keys: Iterable[str]) -> dict[str, int]:
        """How many different phones reported each place, 100 places per read."""
        wanted = sorted(set(place_keys))
        found: dict[str, int] = {}
        for start in range(0, len(wanted), 100):
            keys = [{"pk": k} for k in wanted[start : start + 100]]
            response = self._table.meta.client.batch_get_item(
                RequestItems={self._table.name: {"Keys": keys}}
            )
            for item in response["Responses"].get(self._table.name, []):
                found[item["pk"]] = len(item.get("reporters", ()))
        return found


_STORES: dict[str, FlagStore] = {}


def _dynamo_table(name: str) -> Any:  # pragma: no cover - needs AWS
    # pylint: disable-next=import-outside-toplevel
    import boto3  # type: ignore[import-untyped]

    return boto3.resource("dynamodb").Table(name)


def store() -> FlagStore:
    """Returns the shared store: DynamoDB on AWS, memory elsewhere."""
    if "shared" not in _STORES:
        table = os.environ.get(TABLE_VAR)
        _STORES["shared"] = (
            DynamoFlags(_dynamo_table(table)) if table else MemoryFlags()
        )
    return _STORES["shared"]


def use_store(new_store: Optional[FlagStore]) -> None:
    """Swaps the store, or resets it with None (used by tests)."""
    _STORES.pop("shared", None)
    if new_store is not None:
        _STORES["shared"] = new_store


def report(town: str, name: str, address: str, install_id: str) -> None:
    """Counts one phone's "this place is closed or wrong" report."""
    place_key = key(town, name, address)
    store().add(place_key, fingerprint(place_key, install_id))


def mark_reported(cards: list[Any], town: str) -> list[Any]:
    """Sets reported_closed on every place that two or more phones reported."""
    keys = {key(town, p.name, p.address) for c in cards for p in c.places}
    if not keys:
        return cards
    try:
        counts = store().counts(keys)
    except Exception:  # pylint: disable=broad-exception-caught
        return cards  # A flag lookup should never stop an answer.
    for card in cards:
        for place in card.places:
            seen = counts.get(key(town, place.name, place.address), 0)
            place.reported_closed = seen >= REPORTS_TO_FLAG
    return cards
