"""Match memory: what typed words turned out to mean, learned from people's taps.

Each time someone confirms or rejects a match ("hoodie" -> "clothes"), the vote
is stored. Words with enough agreeing votes are matched straight from memory,
with a confidence that grows as more people agree, so Claude isn't asked again.
Only item words are stored: no device, person or location.
"""

from decimal import Decimal
import os
from typing import Any, Optional, Protocol

from pydantic import BaseModel

from wicked_sorted.skills import rules_pack

TABLE_VAR = "WS_MATCH_TABLE"
MAX_TEXT = 60
# A learned match is trusted once this many people agree and few disagree.
MIN_YES_VOTES = 2
TRUSTED_CONFIDENCE = 0.75
# Claude's own confidence counts as this many votes; people's votes add on top.
AI_WEIGHT = 2


class Votes(BaseModel):
    """People's votes on one typed word meaning one known item."""

    name: str
    yes: int = 0
    no: int = 0
    ai: float = 0.5

    @property
    def confidence(self) -> float:
        """How sure we are, from 0 to 1.

        Starts at Claude's confidence (or one half), then moves toward what
        people say: each yes pulls it up, each no pulls it down.
        """
        return (AI_WEIGHT * self.ai + self.yes) / (AI_WEIGHT + self.yes + self.no)


class MatchStore(Protocol):
    """Where votes are kept."""

    def votes(self, text: str) -> list[Votes]:
        """Returns every name people have voted on for this text."""

    def vote(self, text: str, name: str, correct: bool) -> None:
        """Adds one vote."""

    def remember_ai(self, text: str, name: str, confidence: float) -> None:
        """Keeps Claude's first confidence in a match, as the starting point."""


class MemoryStore:
    """Votes kept in memory, for local runs and tests."""

    def __init__(self) -> None:
        """Starts with no votes."""
        self._votes: dict[str, dict[str, Votes]] = {}

    def votes(self, text: str) -> list[Votes]:
        """Returns every name people have voted on for this text."""
        return list(self._votes.get(text, {}).values())

    def vote(self, text: str, name: str, correct: bool) -> None:
        """Adds one vote."""
        entry = self._entry(text, name)
        if correct:
            entry.yes += 1
        else:
            entry.no += 1

    def remember_ai(self, text: str, name: str, confidence: float) -> None:
        """Keeps Claude's first confidence in a match, as the starting point."""
        entry = self._entry(text, name)
        if "ai" not in entry.model_fields_set:
            entry.ai = confidence

    def _entry(self, text: str, name: str) -> Votes:
        return self._votes.setdefault(text, {}).setdefault(name, Votes(name=name))


class DynamoStore:
    """Votes kept in DynamoDB: one item per text, one counter per name and vote."""

    def __init__(self, table: Any) -> None:
        """Wraps a boto3 DynamoDB Table resource."""
        self._table = table

    def votes(self, text: str) -> list[Votes]:
        """Returns every name people have voted on for this text."""
        item = self._table.get_item(Key={"text": text}).get("Item") or {}
        found: dict[str, Votes] = {}
        for attribute, count in item.items():
            kind, _, name = attribute.partition(":")
            if kind in ("yes", "no", "ai") and name:
                entry = found.setdefault(name, Votes(name=name))
                setattr(entry, kind, float(count) if kind == "ai" else int(count))
        return list(found.values())

    def vote(self, text: str, name: str, correct: bool) -> None:
        """Adds one vote."""
        self._table.update_item(
            Key={"text": text},
            UpdateExpression="ADD #counter :one",
            ExpressionAttributeNames={
                "#counter": f"{'yes' if correct else 'no'}:{name}"
            },
            ExpressionAttributeValues={":one": 1},
        )

    def remember_ai(self, text: str, name: str, confidence: float) -> None:
        """Keeps Claude's first confidence in a match, as the starting point."""
        self._table.update_item(
            Key={"text": text},
            UpdateExpression="SET #ai = if_not_exists(#ai, :confidence)",
            ExpressionAttributeNames={"#ai": f"ai:{name}"},
            ExpressionAttributeValues={
                ":confidence": Decimal(str(round(confidence, 2)))
            },
        )


_STORES: dict[str, MatchStore] = {}


def _dynamo_table(name: str) -> Any:  # pragma: no cover - needs AWS
    # pylint: disable-next=import-outside-toplevel
    import boto3  # type: ignore[import-untyped]

    return boto3.resource("dynamodb").Table(name)


def store() -> MatchStore:
    """Returns the shared store: DynamoDB on AWS, memory elsewhere."""
    if "shared" not in _STORES:
        table = os.environ.get(TABLE_VAR)
        _STORES["shared"] = (
            DynamoStore(_dynamo_table(table)) if table else MemoryStore()
        )
    return _STORES["shared"]


def use_store(new_store: Optional[MatchStore]) -> None:
    """Swaps the store, or resets it with None (used by tests)."""
    _STORES.pop("shared", None)
    if new_store is not None:
        _STORES["shared"] = new_store


def key(text: str) -> str:
    """The form a typed word is stored under."""
    return rules_pack.normalize(text)[:MAX_TEXT]


def trusted(text: str) -> Optional[Votes]:
    """Returns the learned match for this text, if enough people agree on it."""
    votes = store().votes(key(text))
    good = [v for v in votes if v.yes >= MIN_YES_VOTES]
    best = max(good, key=lambda v: v.confidence, default=None)
    if best and best.confidence >= TRUSTED_CONFIDENCE:
        return best
    return None


def learned_confidence(text: str, name: str) -> Optional[float]:
    """Returns people's confidence in this match, if anyone has voted on it."""
    for votes in store().votes(key(text)):
        if votes.name == name:
            return votes.confidence
    return None


def remember_ai(text: str, name: str, confidence: float) -> None:
    """Saves Claude's confidence the first time it matches this text."""
    store().remember_ai(key(text), name, confidence)


def record(text: str, name: str, correct: bool) -> None:
    """Saves one person's yes or no for a match."""
    store().vote(key(text), name, correct)
