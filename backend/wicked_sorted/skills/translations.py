"""Saved translations of card text, so each sentence is translated only once.

Each translation is saved under the language and a fingerprint of the exact
English sentence. When a rule's English text changes, its fingerprint changes
too, so the old translation is never shown again: the new sentence is
translated fresh. Saved translations are also deleted after 180 days, so
nothing that stopped being used hangs around.
"""

import hashlib
import os
import time
from typing import Any, Optional, Protocol

TABLE_VAR = "WS_TRANSLATIONS_TABLE"
KEEP_SECONDS = 180 * 24 * 60 * 60
LANGUAGES = {"es": "Spanish", "pt": "Brazilian Portuguese"}
# DynamoDB reads at most 100 keys at a time.
READ_BATCH = 100


def key(lang: str, english: str) -> str:
    """The saved name of one sentence in one language."""
    digest = hashlib.sha256(english.encode("utf-8")).hexdigest()[:40]
    return f"{lang}#{digest}"


class TranslationStore(Protocol):
    """Where translations are saved."""

    def get_many(self, keys: list[str]) -> dict[str, str]:
        """Returns the saved translations among these keys."""

    def put_many(self, items: dict[str, str]) -> None:
        """Saves translations by key."""


class MemoryTranslations:
    """Translations kept in memory, for local runs and tests."""

    def __init__(self) -> None:
        """Starts with nothing saved."""
        self.saved: dict[str, str] = {}

    def get_many(self, keys: list[str]) -> dict[str, str]:
        """Returns the saved translations among these keys."""
        return {k: self.saved[k] for k in keys if k in self.saved}

    def put_many(self, items: dict[str, str]) -> None:
        """Saves translations by key."""
        self.saved.update(items)


class DynamoTranslations:  # pragma: no cover - needs AWS
    """Translations kept in DynamoDB; deleted after 180 days through the TTL."""

    def __init__(self, resource: Any, table_name: str) -> None:
        """Wraps a boto3 DynamoDB service resource and the table's name."""
        self._resource = resource
        self._name = table_name

    def get_many(self, keys: list[str]) -> dict[str, str]:
        """Returns the saved translations among these keys."""
        found: dict[str, str] = {}
        unique = list(dict.fromkeys(keys))
        for start in range(0, len(unique), READ_BATCH):
            request = {
                self._name: {
                    "Keys": [{"pk": k} for k in unique[start : start + READ_BATCH]]
                }
            }
            while request:
                page = self._resource.batch_get_item(RequestItems=request)
                for item in page.get("Responses", {}).get(self._name, []):
                    found[item["pk"]] = item["text"]
                request = page.get("UnprocessedKeys") or {}
        return found

    def put_many(self, items: dict[str, str]) -> None:
        """Saves translations by key."""
        expires = int(time.time()) + KEEP_SECONDS
        with self._resource.Table(self._name).batch_writer() as batch:
            for pk, text in items.items():
                batch.put_item(Item={"pk": pk, "text": text, "expires": expires})


_STORES: dict[str, TranslationStore] = {}


def store() -> TranslationStore:
    """Returns the shared store: DynamoDB on AWS, memory elsewhere."""
    if "shared" not in _STORES:
        table = os.environ.get(TABLE_VAR)
        if table:  # pragma: no cover - needs AWS
            # pylint: disable-next=import-outside-toplevel
            import boto3  # type: ignore[import-untyped]

            _STORES["shared"] = DynamoTranslations(boto3.resource("dynamodb"), table)
        else:
            _STORES["shared"] = MemoryTranslations()
    return _STORES["shared"]


def use_store(new_store: Optional[TranslationStore]) -> None:
    """Swaps the store, or resets it with None (used by tests)."""
    _STORES.pop("shared", None)
    if new_store is not None:
        _STORES["shared"] = new_store
