import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_matches.py"
spec = importlib.util.spec_from_file_location("check_matches", SCRIPT)
check_matches = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_matches)


def answers(*names):
    """A fake matcher that gives these answers in turn."""
    queue = list(names)
    return lambda text: queue.pop(0)


def test_plain_lookup_comes_first():
    def never(text):
        raise AssertionError("Claude shouldn't be asked")

    assert check_matches.rule_for("pizza box", never) == "ma.recycle.pizza_box"


def test_matcher_answer_maps_to_its_rule():
    assert check_matches.rule_for("hoodie", answers("clothes")) == (
        "ma.dropoff.textiles"
    )
    assert check_matches.rule_for("zzz", answers(None)) == ""


def test_one_odd_answer_does_not_fail_a_case():
    result = check_matches.run_case(
        "hoodie", ["ma.dropoff.textiles"], answers("tire", "clothes", "clothes")
    )
    assert result.passed
    assert result.got == "ma.dropoff.textiles"


def test_two_wrong_answers_fail_a_case():
    result = check_matches.run_case(
        "hoodie", ["ma.dropoff.textiles"], answers("tire", "tire", "clothes")
    )
    assert not result.passed
    assert result.got == "ma.dropoff.tire"


def test_vague_words_must_not_match():
    assert check_matches.run_case("zzz", [], answers(None)).passed


def test_report_names_regressions():
    results = [
        check_matches.Result("hoodie", ["ma.dropoff.textiles"], "", False),
        check_matches.Result("mug", ["ma.trash.dishware"], "ma.trash.dishware", True),
        check_matches.Result(
            "box tv", ["ma.dropoff.crt"], "ma.recycle.cardboard", False
        ),
    ]
    text, regressed = check_matches.report(results, {"hoodie", "mug"})
    assert [r.text for r in regressed] == ["hoodie"]
    assert text.startswith("**1 of 3** cases land on the right rule (last time: 2).")
    assert (
        "### Got worse" in text
        and "| hoodie | ma.dropoff.textiles | no match |" in text
    )
    assert "### Still wrong" in text and "box tv" in text


def test_every_case_expects_real_rules():
    import json

    from wicked_sorted.skills import rules_pack

    rules = {c["rule_id"] for c in rules_pack.load_state_pack()["categories"].values()}
    cases = json.loads(check_matches.CASES.read_text())["cases"]
    assert len({c["text"] for c in cases}) == len(cases)
    for case in cases:
        assert set(case["expect"]) <= rules, case["text"]
