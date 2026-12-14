from datetime import date
from datetime import datetime
import json
import logging
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
import pytest

from wicked_sorted import cost_watch
from wicked_sorted.api.app import app
from wicked_sorted.skills import spend

BOSTON = ZoneInfo("America/New_York")


def _usage(**tokens):
    return SimpleNamespace(usage=SimpleNamespace(**tokens))


def test_cost_counts_input_output_and_cache():
    usage = SimpleNamespace(
        input_tokens=1_000_000,
        output_tokens=100_000,
        cache_read_input_tokens=1_000_000,
        cache_creation_input_tokens=None,
    )
    assert spend.cost("claude-haiku-5-5", usage) == pytest.approx(0.16)
    # An unknown model is never free.
    assert spend.cost("claude-future", SimpleNamespace(input_tokens=1_000_000)) == 4.0


def test_a_request_logs_its_total(caplog):
    spend.start()
    spend.record("claude-opus-5-5", _usage(input_tokens=1000, output_tokens=100))
    spend.record("claude-haiku-5-5", _usage(input_tokens=1000, output_tokens=100))
    spend.record("claude-haiku-5-5", SimpleNamespace())  # a fake with no usage
    with caplog.at_level(logging.INFO, logger="wicked_sorted.spend"):
        spent = spend.finish("/v1/sort/photo")
    assert spent["calls"] == 2
    assert spent["cost"] == round(0.004 + 0.002 + 0.0001 + 0.00005, 6)
    assert json.loads(caplog.records[0].getMessage()) == spent
    spend.start()
    assert spend.finish("/v1/sort")["calls"] == 0


def test_every_request_starts_at_zero(caplog):
    spend.record("claude-haiku-5-5", _usage(input_tokens=5))
    with caplog.at_level(logging.INFO, logger="wicked_sorted.spend"):
        TestClient(app).get("/v1/health")
    assert not [r for r in caplog.records if "request_cost" in r.getMessage()]


def _at(day, hour, cost, path="/v1/sort/photo"):
    moment = datetime(2026, 12, day, hour, tzinfo=BOSTON)
    line = json.dumps({"event": "request_cost", "path": path, "calls": 1, "cost": cost})
    return int(moment.timestamp() * 1000), "INFO wicked_sorted.spend " + line


def test_log_lines_are_read_with_their_time():
    entries = cost_watch.costs(
        [_at(13, 9, 0.01), (0, "no json"), (0, "{bad"), (0, '{"event": "x"}')]
    )
    assert len(entries) == 1
    assert entries[0]["cost"] == 0.01 and entries[0]["time"] > 0


def test_quiet_when_all_is_well():
    entries = cost_watch.costs([_at(13, 9, 0.02), _at(12, 9, 0.2)])
    assert cost_watch.check(entries, 3.0, date(2026, 12, 14)) is None


def test_a_pricey_scan_yesterday_is_emailed():
    entries = cost_watch.costs(
        [_at(13, 9, 0.02), _at(13, 20, 0.08), _at(13, 21, 0.3, path="/v1/listing")]
    )
    subject, body = cost_watch.check(entries, None, date(2026, 12, 14))
    assert (
        subject
        == "Wicked Sorted cost check: 1 of 2 photo scans yesterday cost over $0.05"
    )
    assert "the most: $0.080" in body
    assert "average $0.050 each" in body
    assert "AWS unknown" in body


def test_spend_near_the_cap_or_on_pace_past_it():
    near = cost_watch.check([], 41.0, date(2026, 12, 14))
    assert "over 80% of the $50 cap" in near[0] + near[1]
    pace = cost_watch.check([], 20.0, date(2026, 12, 11))
    assert "At this pace the month ends near $62.00" in pace[1]
    # On the 1st, the whole month that just ended is checked.
    ended = cost_watch.check(
        cost_watch.costs([_at(30, 9, 0.01)]), 45.0, date(2027, 1, 1)
    )
    assert "$45.01" in ended[1]
