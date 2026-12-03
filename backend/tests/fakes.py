"""Fake Claude client for tests: no network calls."""

from types import SimpleNamespace
from typing import Any, Optional


class FakeMessages:
    def __init__(self, parsed: Any, stop_reason: str, error: Optional[Exception]):
        self.parsed = parsed
        self.stop_reason = stop_reason
        self.error = error
        self.calls: list[dict[str, Any]] = []

    async def parse(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(parsed_output=self.parsed, stop_reason=self.stop_reason)


class FakeClient:
    def __init__(self, parsed=None, stop_reason="end_turn", error=None):
        self.messages = FakeMessages(parsed, stop_reason, error)
