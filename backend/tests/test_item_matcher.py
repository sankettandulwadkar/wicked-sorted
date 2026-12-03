from types import SimpleNamespace

import anthropic
import httpx2

from wicked_sorted import orchestrator
from wicked_sorted.agents import item_matcher
from wicked_sorted.agents.item_matcher import Match
from wicked_sorted.models import ItemIn
from wicked_sorted.models import Stream


class SyncMessages:
    def __init__(self, parsed=None, stop_reason="end_turn", error=None):
        self.parsed, self.stop_reason, self.error = parsed, stop_reason, error
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(parsed_output=self.parsed, stop_reason=self.stop_reason)


class SyncClient:
    def __init__(self, **kwargs):
        self.messages = SyncMessages(**kwargs)
        self.options = {}

    def with_options(self, **kwargs):
        self.options = kwargs
        return self


def test_match_keeps_only_known_names():
    client = SyncClient(
        parsed=Match(match="clothes", suggestions=["clothes", "made up", "jar"])
    )
    answer = item_matcher.match_item(client, "hoodie")
    assert answer == Match(match="clothes", suggestions=["jar"])
    call = client.messages.calls[0]
    assert '"hoodie"' in call["messages"][0]["content"]
    assert client.options["max_retries"] == 1


def test_invented_match_is_dropped():
    client = SyncClient(parsed=Match(match="hoverboard"))
    assert item_matcher.match_item(client, "hoverboard") == Match()


def test_failures_return_empty_match():
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    down = SyncClient(error=anthropic.APIConnectionError(request=request))
    assert item_matcher.match_item(down, "x") == Match()
    refused = SyncClient(parsed=Match(match="clothes"), stop_reason="refusal")
    assert item_matcher.match_item(refused, "x") == Match()


def test_cached_matcher_asks_once():
    client = SyncClient(parsed=Match(match="clothes"))
    matcher = item_matcher.cached_matcher(client)
    matcher("Hoodie")
    matcher("Hoodie")
    assert len(client.messages.calls) == 1


def test_unknown_word_sorted_through_match():
    card = orchestrator.sort_items(
        [ItemIn(name="hoodie")], "Somerville", 20.0, lambda text: Match(match="clothes")
    )[0]
    assert card.item == "hoodie"
    assert card.verdict == Stream.DONATE or card.verdict == Stream.SPECIAL_DROPOFF


def test_vague_word_offers_choices():
    choices = Match(suggestions=["glass jar", "drinking glass", "window glass"])
    card = orchestrator.sort_items(
        [ItemIn(name="glass")], "Somerville", 20.0, lambda text: choices
    )[0]
    assert card.verdict == Stream.NOT_SURE
    assert card.suggestions == ["glass jar", "drinking glass", "window glass"]
    assert card.next_step == "Tap the one you mean."


def test_known_name_skips_matcher():
    def matcher(text):
        raise AssertionError("not needed")

    card = orchestrator.sort_items(
        [ItemIn(name="soda can")], "Somerville", 20.0, matcher
    )
    assert card[0].verdict == Stream.RECYCLE
