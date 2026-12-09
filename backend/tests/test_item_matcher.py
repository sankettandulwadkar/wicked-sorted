import threading
from types import SimpleNamespace

import anthropic
import httpx2

from wicked_sorted import orchestrator
from wicked_sorted.agents import item_matcher
from wicked_sorted.agents.item_matcher import Match
from wicked_sorted.models import ItemIn
from wicked_sorted.models import Stream
from wicked_sorted.skills import match_memory
from wicked_sorted.skills import rules_pack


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
        parsed=Match(
            match="clothes", confidence=0.8, suggestions=["clothes", "made up", "jar"]
        )
    )
    answer = item_matcher.match_item(client, "hoodie")
    assert answer == Match(match="clothes", confidence=0.8, suggestions=["jar"])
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
    found = Match(match="clothes", confidence=0.9, suggestions=["shirt"])
    card = orchestrator.sort_items(
        [ItemIn(name="hoodie")], "Somerville", 20.0, lambda text: found
    )[0]
    assert card.item == "hoodie"
    assert card.verdict in (Stream.DONATE, Stream.SPECIAL_DROPOFF)
    assert card.matched_as == "clothes"
    assert card.match_confidence == 0.9
    assert card.suggestions == ["shirt"]


def test_vague_word_offers_choices():
    choices = Match(suggestions=["glass jar", "drinking glass", "window glass"])
    card = orchestrator.sort_items(
        [ItemIn(name="glass")], "Somerville", 20.0, lambda text: choices
    )[0]
    assert card.verdict == Stream.NOT_SURE
    assert card.suggestions == ["glass jar", "drinking glass", "window glass"]
    assert card.next_step.startswith("Tap the one you mean")


def test_known_name_skips_matcher():
    def matcher(text):
        raise AssertionError("not needed")

    card = orchestrator.sort_items(
        [ItemIn(name="soda can")], "Somerville", 20.0, matcher
    )
    assert card[0].verdict == Stream.RECYCLE


def test_unknown_items_are_matched_at_the_same_time():
    # Each fake call waits for the other two; one at a time, it would time out.
    together = threading.Barrier(3, timeout=5)

    def matcher(text):
        together.wait()
        return Match(match="clothes", confidence=0.9)

    names = ["hoodie", "cardigan", "poncho"]
    cards = orchestrator.sort_items(
        [ItemIn(name=n) for n in names], "Somerville", 20.0, matcher
    )
    assert [c.item for c in cards] == names
    assert all(c.matched_as == "clothes" for c in cards)


def test_a_general_word_match_asks_the_matcher():
    # "box" alone would say cardboard; the matcher knows a tube TV.
    found = Match(match="tube tv", confidence=0.9)
    card = orchestrator.sort_items(
        [ItemIn(name="boxy tv set")], "Somerville", 20.0, lambda text: found
    )[0]
    assert card.rule_ids == ["ma.dropoff.crt"]
    assert card.matched_as == "tube tv"


def test_a_general_word_match_stays_when_the_matcher_has_nothing():
    card = orchestrator.sort_items(
        [ItemIn(name="cereal box")], "Somerville", 20.0, lambda text: Match()
    )[0]
    assert card.verdict == Stream.RECYCLE
    assert card.matched_as == ""


def test_loose_matches():
    assert rules_pack.is_loose_match("cereal box")
    assert not rules_pack.is_loose_match("box")
    assert not rules_pack.is_loose_match("boxes")
    assert not rules_pack.is_loose_match("pizza box")
    assert not rules_pack.is_loose_match("zzz")


def test_alkaline_batteries_go_in_the_trash():
    card = orchestrator.sort_items([ItemIn(name="AA batteries")], "Somerville", 20.0)[0]
    assert card.verdict == Stream.TRASH
    assert "alkaline" in card.next_step


def test_people_raise_confidence_then_skip_claude():
    client = SyncClient(parsed=Match(match="clothes", confidence=0.6))
    matcher = item_matcher.cached_matcher(client)
    assert matcher("hoodie").confidence == 0.6
    match_memory.record("hoodie", "clothes", True)
    assert matcher("hoodie").confidence == 0.73  # (2 * 0.6 + 1) / 3
    match_memory.record("Hoodie!", "clothes", True)
    learned = matcher("hoodie")
    assert learned.learned and learned.match == "clothes"
    assert learned.confidence == 0.8  # (2 * 0.6 + 2) / 4
    assert len(client.messages.calls) == 1


def test_people_saying_no_turns_match_into_choices():
    client = SyncClient(parsed=Match(match="mug", confidence=0.55, suggestions=["jar"]))
    matcher = item_matcher.cached_matcher(client)
    for _ in range(3):
        match_memory.record("tumbler", "mug", False)
    answer = matcher("tumbler")
    assert answer.match is None
    assert answer.suggestions == ["mug", "jar"]


def test_learned_match_offers_other_voted_names():
    for _ in range(3):
        match_memory.record("bomber", "jacket", True)
    match_memory.record("bomber", "coat", True)
    answer = item_matcher.cached_matcher(SyncClient())("bomber")
    assert answer.match == "jacket" and answer.suggestions == ["coat"]


def test_unmatched_answer_passes_through_blend():
    assert item_matcher.blend("x", Match(suggestions=["jar"])) == Match(
        suggestions=["jar"]
    )


def test_match_is_logged_for_us(caplog):
    import json
    import logging

    from wicked_sorted.agents.item_matcher import log_match

    with caplog.at_level(logging.INFO, logger="wicked_sorted.match"):
        log_match("Bomber", item_matcher.Match(match="jacket", confidence=0.8))
    line = json.loads(caplog.records[-1].getMessage())
    assert line["text"] == "bomber"
    assert line["match"] == "jacket"
    assert line["confidence"] == 0.8


def test_prompt_lists_each_category_with_what_belongs_in_it():
    text = item_matcher._categories_text()
    assert "- Electronics: anything with a plug, battery or circuit board" in text
    assert "wireless mouse" in text
    assert text.count("\n") + 1 == len(rules_pack.load_state_pack()["categories"])
