"""What each request spends on Claude, written to the log for the cost watcher.

Every Claude call adds its token cost to the running request. When the request
ends, one JSON line ("request_cost") records the path, the number of calls and
the dollars spent. Lambda runs one request at a time per copy, so a shared
running total is safe there; the lock covers the threads inside one request.
"""

import json
import logging
import threading
from typing import Any

LOG = logging.getLogger("wicked_sorted.spend")
# Lambda only shows warnings by default; these lines are what the watcher reads.
LOG.setLevel(logging.INFO)

# Dollars per million tokens: input, output, cache reads.
PRICES: dict[str, tuple[float, float, float]] = {
    "claude-opus-5-5": (4.00, 20.00, 0.20),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
}
# An unknown model is priced like the most expensive one, never as free.
FALLBACK = PRICES["claude-opus-5-5"]

_LOCK = threading.Lock()
_RUNNING = {"cost": 0.0, "calls": 0}


def cost(model: str, usage: Any) -> float:
    """Dollars for one call, from the response's usage."""
    price_in, price_out, price_cache = PRICES.get(model, FALLBACK)
    tokens_in = (getattr(usage, "input_tokens", 0) or 0) + (
        getattr(usage, "cache_creation_input_tokens", 0) or 0
    )
    cached = getattr(usage, "cache_read_input_tokens", 0) or 0
    tokens_out = getattr(usage, "output_tokens", 0) or 0
    return (
        tokens_in * price_in + cached * price_cache + tokens_out * price_out
    ) / 1_000_000


def record(model: str, response: Any) -> None:
    """Adds one Claude call to the running request; skips answers with no usage."""
    usage = getattr(response, "usage", None)
    if usage is None:
        return
    dollars = cost(model, usage)
    with _LOCK:
        _RUNNING["cost"] += dollars
        _RUNNING["calls"] += 1


def start() -> None:
    """Starts a new request at zero."""
    with _LOCK:
        _RUNNING["cost"] = 0.0
        _RUNNING["calls"] = 0


def finish(path: str) -> dict[str, Any]:
    """Logs what the request spent, if it called Claude, and returns it."""
    with _LOCK:
        spent = {
            "event": "request_cost",
            "path": path,
            "calls": int(_RUNNING["calls"]),
            "cost": round(_RUNNING["cost"], 6),
        }
    if spent["calls"]:
        LOG.info(json.dumps(spent))
    return spent
