"""Usage limits: daily caps per phone and per network, and one vote per phone per word.

The app makes up a random ID on first launch and sends it with each request.
The server never stores that ID as is: only a hash of it, inside counters that
expire after a day. Per-network (IP) caps back this up for requests without an ID.
A vote is remembered as a hash of the phone ID and the word, so a phone can teach
the matcher a word only once, and neither the phone nor the word can be read back.
"""

from datetime import datetime
from hashlib import sha256
import os
import time
from typing import Any, Optional, Protocol
from zoneinfo import ZoneInfo

TABLE_VAR = "WS_USAGE_TABLE"
SCALE_VAR = "WS_LIMIT_SCALE"
DAY_SECONDS = 24 * 60 * 60
BOSTON = ZoneInfo("America/New_York")

# kind: (per phone, per network, the message shown at the limit)
LIMITS: dict[str, tuple[int, int, str]] = {
    "scan": (10, 40, "You've used today's 10 scans. More tomorrow."),
    "search": (30, 120, "You've used today's 30 searches. More tomorrow."),
    "address": (10, 60, "You've looked up 10 addresses today. More tomorrow."),
    # Suggestions come as the person types, a few per address.
    "address_suggest": (200, 1000, "Too many address searches today. More tomorrow."),
    "report": (
        20,
        100,
        "You've sent a lot of reports today. Thank you! More tomorrow.",
    ),
    # "Write a listing" asks Claude each time.
    "listing": (10, 60, "You've written 10 listings today. More tomorrow."),
    # Thumbs and taps on Directions, Call and so on, for the pilot totals.
    "event": (300, 2000, "Too many requests today. More tomorrow."),
}
# Every sort request, including follow-ups like answering "Does it still work?".
SORT_CALLS_PER_NETWORK = 400
BUSY_MESSAGE = "Too many requests from this network today. Please try tomorrow."


class CounterStore(Protocol):
    """Where counters and one-time claims are kept."""

    def take(self, counter: str, limit: int) -> bool:
        """Counts one use; False if the counter is already at its limit."""

    def claim(self, once: str) -> bool:
        """True the first time this key is claimed, False after that."""

    def give_back(self, counter: str) -> None:
        """Takes back one counted use, never going below zero."""


class MemoryCounters:
    """Counters kept in memory, for local runs and tests."""

    def __init__(self) -> None:
        """Starts with no counts."""
        self._counts: dict[str, int] = {}
        self._claimed: set[str] = set()

    def take(self, counter: str, limit: int) -> bool:
        """Counts one use; False if the counter is already at its limit."""
        if self._counts.get(counter, 0) >= limit:
            return False
        self._counts[counter] = self._counts.get(counter, 0) + 1
        return True

    def claim(self, once: str) -> bool:
        """True the first time this key is claimed, False after that."""
        if once in self._claimed:
            return False
        self._claimed.add(once)
        return True

    def give_back(self, counter: str) -> None:
        """Takes back one counted use, never going below zero."""
        if self._counts.get(counter, 0) > 0:
            self._counts[counter] -= 1


class DynamoCounters:
    """Counters in DynamoDB. Daily counters expire through the table's TTL."""

    def __init__(self, table: Any) -> None:
        """Wraps a boto3 DynamoDB Table resource."""
        self._table = table

    def take(self, counter: str, limit: int) -> bool:
        """Counts one use; False if the counter is already at its limit."""
        try:
            self._table.update_item(
                Key={"pk": counter},
                UpdateExpression="ADD #count :one SET #expires = :expires",
                ConditionExpression="attribute_not_exists(#count) OR #count < :limit",
                ExpressionAttributeNames={"#count": "count", "#expires": "expires"},
                ExpressionAttributeValues={
                    ":one": 1,
                    ":limit": limit,
                    ":expires": int(time.time()) + 2 * DAY_SECONDS,
                },
            )
        except self._table.meta.client.exceptions.ConditionalCheckFailedException:
            return False
        return True

    def claim(self, once: str) -> bool:
        """True the first time this key is claimed, False after that."""
        try:
            self._table.put_item(
                Item={"pk": once}, ConditionExpression="attribute_not_exists(pk)"
            )
        except self._table.meta.client.exceptions.ConditionalCheckFailedException:
            return False
        return True

    def give_back(self, counter: str) -> None:
        """Takes back one counted use, never going below zero."""
        try:
            self._table.update_item(
                Key={"pk": counter},
                UpdateExpression="ADD #count :minus",
                ConditionExpression="#count > :zero",
                ExpressionAttributeNames={"#count": "count"},
                ExpressionAttributeValues={":minus": -1, ":zero": 0},
            )
        except self._table.meta.client.exceptions.ConditionalCheckFailedException:
            pass


_STORES: dict[str, CounterStore] = {}


def _dynamo_table(name: str) -> Any:  # pragma: no cover - needs AWS
    # pylint: disable-next=import-outside-toplevel
    import boto3  # type: ignore[import-untyped]

    return boto3.resource("dynamodb").Table(name)


def store() -> CounterStore:
    """Returns the shared store: DynamoDB on AWS, memory elsewhere."""
    if "shared" not in _STORES:
        table = os.environ.get(TABLE_VAR)
        _STORES["shared"] = (
            DynamoCounters(_dynamo_table(table)) if table else MemoryCounters()
        )
    return _STORES["shared"]


def use_store(new_store: Optional[CounterStore]) -> None:
    """Swaps the store, or resets it with None (used by tests)."""
    _STORES.pop("shared", None)
    if new_store is not None:
        _STORES["shared"] = new_store


def _hash(*parts: str) -> str:
    return sha256("\x1f".join(parts).encode()).hexdigest()[:32]


def _today() -> str:
    return datetime.now(BOSTON).strftime("%Y-%m-%d")


def _scale() -> int:
    """How many times the normal limits this stage allows.

    The dev stage sets WS_LIMIT_SCALE so testers aren't stopped after 10 scans;
    production leaves it unset and keeps the normal limits.
    """
    try:
        return max(1, int(os.environ.get(SCALE_VAR, "1")))
    except ValueError:
        return 1


def check(kind: str, install_id: str, network: str) -> Optional[str]:
    """Counts one scan or typed search. Returns the message to show at the limit."""
    per_phone, per_network, message = LIMITS[kind]
    scale = _scale()
    per_phone, per_network = per_phone * scale, per_network * scale
    if scale > 1:
        message = "You've reached today's testing limit. More tomorrow."
    day = _today()
    if install_id and not store().take(f"{kind}#{day}#{_hash(install_id)}", per_phone):
        return message
    if not store().take(f"{kind}#{day}#net#{_hash(network)}", per_network):
        return message if install_id else BUSY_MESSAGE
    return None


def refund(kind: str, install_id: str, network: str) -> None:
    """Gives back a use counted by check(), such as a photo that couldn't be read."""
    day = _today()
    if install_id:
        store().give_back(f"{kind}#{day}#{_hash(install_id)}")
    store().give_back(f"{kind}#{day}#net#{_hash(network)}")


def check_sort_call(network: str) -> Optional[str]:
    """Counts any sort request from a network; a backstop against scripted use."""
    counter = f"sort#{_today()}#net#{_hash(network)}"
    limit = SORT_CALLS_PER_NETWORK * _scale()
    return None if store().take(counter, limit) else BUSY_MESSAGE


def first_vote(install_id: str, word: str) -> bool:
    """True if this phone hasn't voted on this word before.

    Requests without a phone ID can't vote.
    """
    return bool(install_id) and store().claim(f"vote#{_hash(install_id, word)}")
