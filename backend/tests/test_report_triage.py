from datetime import date
import json

import anthropic
import httpx2

from tests.test_item_matcher import SyncClient
from wicked_sorted import report_triage
from wicked_sorted.report_triage import Edit
from wicked_sorted.report_triage import Triage

SECRET = "my neighbor Pat at 12 Elm St said so"


def _report(day="2026-12-10", **fields):
    return {
        "day": day,
        "town": "Boston",
        "item": "pizza box",
        "verdict": "trash",
        "rule_ids": ["ma.recycle.pizza_box"],
        "reason": "wrong_bin",
        "place": "",
        "note": "",
        **fields,
    }


def _rules(tmp_path):
    folder = tmp_path / "ma"
    folder.mkdir()
    (folder / "state.json").write_text(
        json.dumps({"categories": {"box": {"names": ["box"], "prep": "Flatten."}}})
    )
    return tmp_path


def test_recent_keeps_yesterday_only():
    reports = [_report(day="2026-12-09"), _report(), _report(day="2026-12-11")]
    assert report_triage.recent(reports, date(2026, 12, 11)) == [reports[1]]


def test_reports_are_grouped_biggest_first_with_notes():
    groups = report_triage.group(
        [
            _report(item="foam cup"),
            _report(note="greasy is fine"),
            _report(),
        ]
    )
    assert [(g["item"], g["count"]) for g in groups] == [
        ("pizza box", 2),
        ("foam cup", 1),
    ]
    assert groups[0]["notes"] == ["greasy is fine"]


def test_prompt_has_notes_and_the_town_rules():
    prompt = report_triage.prompt_for(report_triage.group([_report(note=SECRET)]))
    assert SECRET in prompt
    assert "--- ma/state.json" in prompt
    assert "--- ma/towns/boston.json" in prompt
    assert "Never quote or" in prompt


def test_safe_edits_apply_and_unsafe_ones_dont(tmp_path):
    root = _rules(tmp_path)
    good = Edit(
        file="ma/state.json",
        pointer="/categories/box/names",
        value='["box", "cereal box"]',
        why="Cereal boxes are common.",
    )
    assert report_triage.apply(good, root)
    saved = json.loads((root / "ma/state.json").read_text())
    assert saved["categories"]["box"]["names"] == ["box", "cereal box"]
    bad = [
        good,  # no change any more
        good.model_copy(update={"file": "../secrets.json"}),
        good.model_copy(update={"file": "ma/nope.json"}),
        good.model_copy(update={"pointer": "/categories/box/new_field"}),
        good.model_copy(update={"pointer": ""}),
        good.model_copy(update={"value": "not json"}),
        good.model_copy(update={"value": '"a string, not a list"'}),
    ]
    assert not any(report_triage.apply(edit, root) for edit in bad)
    # List items can be fixed by index.
    first = good.model_copy(
        update={"pointer": "/categories/box/names/0", "value": '"boxes"'}
    )
    assert report_triage.apply(first, root)


def test_triage_writes_a_body_without_notes(tmp_path):
    root = _rules(tmp_path)
    edit = Edit(
        file="ma/state.json",
        pointer="/categories/box/prep",
        value='"Flatten it."',
        why="Clearer.",
    )
    asked = []

    def ask(prompt):
        asked.append(prompt)
        return Triage(summary="One real fix.", edits=[edit])

    reports = [_report(note=SECRET), _report(reason="place_wrong", place="A | B")]
    applied, body = report_triage.triage(reports, ask, root)
    assert applied == [edit]
    assert SECRET in asked[0]
    assert SECRET not in body
    assert "**2 reports**: 1 wrong bin, 1 place wrong" in body
    assert "| Boston | pizza box | trash | place_wrong | A / B | 1 |" in body
    assert "One real fix." in body
    assert "`ma/state.json` `/categories/box/prep`: Clearer." in body


def test_no_reports_or_no_answer(tmp_path):
    assert report_triage.triage([], lambda p: None) == ([], "")
    applied, body = report_triage.triage([_report()], lambda p: None, _rules(tmp_path))
    assert applied == []
    assert "Claude's read" not in body


def test_claude_answers_are_checked():
    answer = Triage(summary="Nothing to fix.")
    assert report_triage.ask_claude(SyncClient(parsed=answer), "p") == answer
    cut = SyncClient(parsed=answer, stop_reason="max_tokens")
    assert report_triage.ask_claude(cut, "p") is None
    error = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://x"))
    assert report_triage.ask_claude(SyncClient(error=error), "p") is None
