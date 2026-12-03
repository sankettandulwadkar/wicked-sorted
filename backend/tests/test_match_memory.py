from wicked_sorted.skills import match_memory


class FakeTable:
    def __init__(self):
        self.items = {}

    def get_item(self, Key):  # noqa: N803 - boto3 argument name
        item = self.items.get(Key["text"])
        return {"Item": dict(item)} if item else {}

    def update_item(  # noqa: N803 - boto3 argument names
        self, Key, UpdateExpression, ExpressionAttributeNames, ExpressionAttributeValues
    ):
        item = self.items.setdefault(Key["text"], {"text": Key["text"]})
        names = ExpressionAttributeNames
        if UpdateExpression == "ADD #counter :one":
            item[names["#counter"]] = item.get(names["#counter"], 0) + 1
        else:
            assert UpdateExpression == "SET #ai = if_not_exists(#ai, :confidence)"
            item.setdefault(names["#ai"], ExpressionAttributeValues[":confidence"])


def test_dynamo_store_counts_votes():
    table = FakeTable()
    store = match_memory.DynamoStore(table)
    store.vote("hoodie", "clothes", True)
    store.vote("hoodie", "clothes", True)
    store.vote("hoodie", "shirt", False)
    store.remember_ai("hoodie", "clothes", 0.8)
    store.remember_ai("hoodie", "clothes", 0.1)
    votes = {v.name: (v.yes, v.no, v.ai) for v in store.votes("hoodie")}
    assert votes == {"clothes": (2, 0, 0.8), "shirt": (0, 1, 0.5)}
    assert store.votes("nothing") == []


def test_trusted_needs_enough_agreement():
    match_memory.record("hoodie", "clothes", True)
    assert match_memory.trusted("hoodie") is None
    match_memory.record("hoodie", "clothes", True)
    assert match_memory.trusted("hoodie").name == "clothes"
    match_memory.record("hoodie", "clothes", False)
    assert match_memory.trusted("hoodie") is None  # 3/5 = 0.6


def test_confidence_starts_at_half():
    assert match_memory.Votes(name="x").confidence == 0.5
    assert match_memory.learned_confidence("never typed", "x") is None


def test_text_is_normalized_and_trimmed():
    assert match_memory.key("Can I recycle a HOODIE?") == "hoodie"
    assert len(match_memory.key("x" * 200)) == match_memory.MAX_TEXT


def test_store_defaults_to_memory():
    match_memory.use_store(None)
    assert isinstance(match_memory.store(), match_memory.MemoryStore)


def test_claude_confidence_is_the_starting_point():
    match_memory.remember_ai("bomber", "jacket", 0.8)
    match_memory.remember_ai("bomber", "jacket", 0.2)
    assert match_memory.learned_confidence("bomber", "jacket") == 0.8
    match_memory.record("bomber", "jacket", True)
    assert match_memory.learned_confidence("bomber", "jacket") == (1.6 + 1) / 3
