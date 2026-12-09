from types import SimpleNamespace

from wicked_sorted.skills import usage_limits


class ConditionFailed(Exception):
    pass


class FakeTable:
    """Just enough of a boto3 Table for the conditional writes."""

    def __init__(self):
        self.items = {}
        self.meta = SimpleNamespace(
            client=SimpleNamespace(
                exceptions=SimpleNamespace(
                    ConditionalCheckFailedException=ConditionFailed
                )
            )
        )

    def update_item(self, Key, ExpressionAttributeValues, **_):  # noqa: N803
        count = self.items.get(Key["pk"], {}).get("count", 0)
        if ":minus" in ExpressionAttributeValues:
            if count <= 0:
                raise ConditionFailed
            self.items[Key["pk"]]["count"] = count - 1
            return
        if count >= ExpressionAttributeValues[":limit"]:
            raise ConditionFailed
        self.items[Key["pk"]] = {
            "count": count + 1,
            "expires": ExpressionAttributeValues[":expires"],
        }

    def put_item(self, Item, **_):  # noqa: N803
        if Item["pk"] in self.items:
            raise ConditionFailed
        self.items[Item["pk"]] = Item


def test_dynamo_counters_stop_at_the_limit_and_expire():
    table = FakeTable()
    counters = usage_limits.DynamoCounters(table)
    assert counters.take("scan#x", 2)
    assert counters.take("scan#x", 2)
    assert not counters.take("scan#x", 2)
    assert table.items["scan#x"]["expires"] > 0


def test_dynamo_claims_once():
    counters = usage_limits.DynamoCounters(FakeTable())
    assert counters.claim("vote#a")
    assert not counters.claim("vote#a")


def test_phone_ids_are_never_stored_as_is():
    table = FakeTable()
    usage_limits.use_store(usage_limits.DynamoCounters(table))
    usage_limits.check("scan", "my-phone-id", "203.0.113.5")
    usage_limits.first_vote("my-phone-id", "hoodie")
    stored = " ".join(table.items)
    assert "my-phone-id" not in stored
    assert "203.0.113.5" not in stored
    assert "hoodie" not in stored


def test_network_limit_applies_without_a_phone_id():
    for _ in range(40):
        assert usage_limits.check("scan", "", "net") is None
    assert usage_limits.check("scan", "", "net") == usage_limits.BUSY_MESSAGE


def test_sort_calls_have_a_network_backstop(monkeypatch):
    monkeypatch.setattr(usage_limits, "SORT_CALLS_PER_NETWORK", 1)
    assert usage_limits.check_sort_call("net") is None
    assert usage_limits.check_sort_call("net") == usage_limits.BUSY_MESSAGE


def test_store_defaults_to_memory(monkeypatch):
    monkeypatch.delenv(usage_limits.TABLE_VAR, raising=False)
    usage_limits.use_store(None)
    assert isinstance(usage_limits.store(), usage_limits.MemoryCounters)


def test_dynamo_give_back_never_goes_below_zero():
    table = FakeTable()
    counters = usage_limits.DynamoCounters(table)
    counters.give_back("scan#x")
    assert "scan#x" not in table.items
    counters.take("scan#x", 2)
    counters.give_back("scan#x")
    counters.give_back("scan#x")
    assert table.items["scan#x"]["count"] == 0


def test_refund_gives_a_scan_back():
    for _ in range(10):
        assert usage_limits.check("scan", "phone", "net") is None
    assert usage_limits.check("scan", "phone", "net")
    usage_limits.refund("scan", "phone", "net")
    assert usage_limits.check("scan", "phone", "net") is None


def test_dev_stage_scales_the_limits(monkeypatch):
    monkeypatch.setenv(usage_limits.SCALE_VAR, "3")
    for _ in range(30):
        assert usage_limits.check("scan", "tester", "net-dev") is None
    assert "testing limit" in usage_limits.check("scan", "tester", "net-dev")


def test_a_bad_scale_keeps_the_normal_limits(monkeypatch):
    monkeypatch.setenv(usage_limits.SCALE_VAR, "lots")
    for _ in range(10):
        assert usage_limits.check("scan", "phone", "net-bad") is None
    assert usage_limits.check("scan", "phone", "net-bad").startswith("You've used")
