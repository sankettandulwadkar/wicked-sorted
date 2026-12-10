import anthropic
from fastapi.testclient import TestClient
import httpx2

from tests.test_item_matcher import SyncClient
from wicked_sorted.agents import translator
from wicked_sorted.agents.translator import Translated
from wicked_sorted.api.app import app
from wicked_sorted.api.app import card_translator
from wicked_sorted.models import Card
from wicked_sorted.models import Place
from wicked_sorted.models import Stream
from wicked_sorted.skills import translations


class FakeTranslator:
    """Puts "[es] " in front of each sentence and counts what it was asked."""

    def __init__(self, fail=False):
        self.asked = []
        self.fail = fail

    def __call__(self, lang, texts):
        self.asked.append((lang, list(texts)))
        return None if self.fail else [f"[{lang}] {t}" for t in texts]


CARD = Card(
    item="winter coat",
    verdict=Stream.DONATE,
    reason="Warm coats are always needed.",
    next_step="Drop it at a bin.",
    safety_tip="",
    suggestions=["coat"],
    places=[
        Place(
            name="Second Chances",
            note="Bins across Boston.",
            hours="Mon 9 AM to 5 PM",
            action_label="Find a bin",
        )
    ],
)


def test_cards_are_translated_and_the_english_name_is_kept():
    fake = FakeTranslator()
    [card] = translator.translate_cards([CARD], "es", fake)
    assert card.item == "winter coat"
    assert card.names == {"winter coat": "[es] winter coat", "coat": "[es] coat"}
    assert card.suggestions == ["coat"]
    assert card.reason == "[es] Warm coats are always needed."
    assert card.places[0].name == "Second Chances"
    assert card.places[0].hours == "[es] Mon 9 AM to 5 PM"
    # The app labels the next-step buttons itself.
    assert card.places[0].action_label == "Find a bin"
    # Empty text is never sent to Claude.
    assert "" not in fake.asked[0][1]


def test_each_sentence_is_translated_only_once():
    fake = FakeTranslator()
    translator.translate_cards([CARD], "pt", fake)
    translator.translate_cards([CARD, CARD], "pt", fake)
    assert len(fake.asked) == 1


def test_a_changed_sentence_is_translated_fresh_never_stale():
    fake = FakeTranslator()
    translator.translate_cards([CARD], "es", fake)
    changed = CARD.model_copy(update={"reason": "Coats go to the shelter now."})
    [card] = translator.translate_cards([changed], "es", fake)
    assert card.reason == "[es] Coats go to the shelter now."
    assert fake.asked[1][1] == ["Coats go to the shelter now."]


def test_english_and_unknown_languages_are_left_alone():
    fake = FakeTranslator()
    assert translator.translate_cards([CARD], "en", fake) == [CARD]
    assert translator.translate_cards([CARD], "fr", fake) == [CARD]
    assert not fake.asked


def test_a_failed_translation_shows_english_and_saves_nothing():
    fake = FakeTranslator(fail=True)
    [card] = translator.translate_cards([CARD], "es", fake)
    assert card.reason == CARD.reason
    assert card.names == {}
    assert translations.store().get_many([translations.key("es", CARD.reason)]) == {}
    # No Claude key: English too.
    [card] = translator.translate_cards([CARD], "es", None)
    assert card.reason == CARD.reason


def test_big_piles_are_sent_in_batches():
    fake = FakeTranslator()
    texts = [f"Sentence {n}." for n in range(translator.BATCH + 5)]
    done = translator.translate_texts("es", texts, fake)
    assert len(done) == len(texts)
    assert sorted(len(chunk) for _, chunk in fake.asked) == [5, translator.BATCH]


def test_claude_is_asked_with_the_rules_and_its_answer_is_checked():
    client = SyncClient(parsed=Translated(translations=["Hola.", "Adiós."]))
    assert translator.ask_claude(client, "es", ["Hello.", "Bye."]) == [
        "Hola.",
        "Adiós.",
    ]
    prompt = client.messages.calls[0]["messages"][0]["content"]
    assert "Spanish" in prompt and '["Hello.", "Bye."]' in prompt
    assert "never soften or drop a warning" in prompt
    # A missing or empty translation means none are used.
    client = SyncClient(parsed=Translated(translations=["Hola."]))
    assert translator.ask_claude(client, "es", ["Hello.", "Bye."]) is None
    client = SyncClient(parsed=Translated(translations=["Hola.", " "]))
    assert translator.ask_claude(client, "es", ["Hello.", "Bye."]) is None
    client = SyncClient(stop_reason="max_tokens")
    assert translator.ask_claude(client, "pt", ["Hello."]) is None
    error = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://x"))
    assert translator.ask_claude(SyncClient(error=error), "pt", ["Hello."]) is None


def test_the_sort_endpoint_answers_in_the_chosen_language():
    fake = FakeTranslator()
    app.dependency_overrides[card_translator] = lambda: fake
    client = TestClient(app)
    body = client.post(
        "/v1/sort",
        json={"town": "Somerville", "items": [{"name": "paper"}], "lang": "pt"},
    ).json()
    card = body["cards"][0]
    assert card["item"] == "paper"
    assert card["names"] == {"paper": "[pt] paper"}
    assert card["next_step"].startswith("[pt] ")
    bad = client.post(
        "/v1/sort", json={"town": "Somerville", "items": [{"name": "x"}], "lang": "fr"}
    )
    assert bad.status_code == 422


def test_the_photo_endpoint_answers_in_the_chosen_language():
    from tests.fakes import FakeClient
    from wicked_sorted.agents.vision import VisionItem
    from wicked_sorted.agents.vision import VisionResult
    from wicked_sorted.api.app import vision_client

    fake = FakeTranslator()
    app.dependency_overrides[card_translator] = lambda: fake
    app.dependency_overrides[vision_client] = lambda: FakeClient(
        parsed=VisionResult(items=[VisionItem(name="paper")])
    )
    try:
        body = (
            TestClient(app)
            .post(
                "/v1/sort/photo",
                files={"photo": ("pile.jpg", b"img", "image/jpeg")},
                data={"town": "Somerville", "lang": "es"},
            )
            .json()
        )
    finally:
        app.dependency_overrides.pop(vision_client, None)
    assert body["cards"][0]["names"] == {"paper": "[es] paper"}


def test_photo_names_are_shown_in_the_chosen_language():
    from tests.fakes import FakeClient
    from wicked_sorted.agents.vision import VisionItem
    from wicked_sorted.agents.vision import VisionResult
    from wicked_sorted.api.app import vision_client

    app.dependency_overrides[card_translator] = lambda: FakeTranslator()
    app.dependency_overrides[vision_client] = lambda: FakeClient(
        parsed=VisionResult(items=[VisionItem(name="pizza box")])
    )
    try:
        body = (
            TestClient(app)
            .post(
                "/v1/identify",
                files={"photo": ("pile.jpg", b"img", "image/jpeg")},
                data={"lang": "pt"},
            )
            .json()
        )
    finally:
        app.dependency_overrides.pop(vision_client, None)
    assert body["items"][0]["name"] == "pizza box"
    assert body["items"][0]["label"] == "[pt] pizza box"
