"""Weekly match check: does typing a word still land on the right rule?

Runs every case in match_check/cases.json through the same path the app uses
(the plain name lookup, then Claude's item matcher) and compares the result
with match_check/baseline.json, the cases that passed last time.

A case that passed before and fails now is a regression. Claude's answers vary
a little from run to run, so a failing case is tried twice more and counts as
failing only if it fails at least two of the three tries.

  python scripts/check_matches.py            # report only
  python scripts/check_matches.py --update   # also rewrite the baseline

Writes match_check/report.md and exits 1 when anything regressed, so CI can
open a pull request with the new baseline and the report for review.
Needs ANTHROPIC_API_KEY.
"""

import argparse
import json
from pathlib import Path
import sys
from typing import Callable, NamedTuple, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# pylint: disable=wrong-import-position
from wicked_sorted.skills import rules_pack  # noqa: E402

CHECK = ROOT / "match_check"
CASES = CHECK / "cases.json"
BASELINE = CHECK / "baseline.json"
REPORT = CHECK / "report.md"
TRIES = 3

# Typed text -> the known name the matcher picked, or None for "no match".
Resolve = Callable[[str], Optional[str]]


class Result(NamedTuple):
    """How one case came out."""

    text: str
    expect: list[str]
    got: str  # the rule_id it landed on, or "" for no match
    passed: bool


def rule_for(text: str, resolve: Resolve) -> str:
    """The rule a typed word lands on: plain lookup first, then the matcher."""
    category = rules_pack.find_category(text)
    if category is None or rules_pack.is_loose_match(text):
        name = resolve(text)
        better = rules_pack.find_category(name) if name else None
        category = better or category
    return category.rule_id if category else ""


def _passes(got: str, expect: list[str]) -> bool:
    return got in expect if expect else got == ""


def run_case(text: str, expect: list[str], resolve: Resolve) -> Result:
    """Checks one case, retrying a failure so one odd answer doesn't count."""
    answers = [rule_for(text, resolve)]
    if not _passes(answers[0], expect):
        answers += [rule_for(text, resolve) for _ in range(TRIES - 1)]
    fails = sum(not _passes(a, expect) for a in answers)
    passed = fails < 2
    got = next((a for a in answers if _passes(a, expect) == passed), answers[0])
    return Result(text, expect, got, passed)


def report(results: list[Result], before: set[str]) -> tuple[str, list[Result]]:
    """The markdown report, and the cases that passed before but fail now."""
    regressed = [r for r in results if not r.passed and r.text in before]
    fixed = [r for r in results if r.passed and r.text not in before]
    still = [r for r in results if not r.passed and r.text not in before]
    passed = sum(r.passed for r in results)
    lines = [
        f"**{passed} of {len(results)}** cases land on the right rule "
        f"(last time: {len(before)}).",
        "",
    ]
    for title, group in (
        ("Got worse", regressed),
        ("Still wrong", still),
        ("Now right", fixed),
    ):
        if group:
            lines += [f"### {title}", "", "| Typed | Expected | Got |", "|---|---|---|"]
            lines += [
                f"| {r.text} | {', '.join(r.expect) or 'choices'} | "
                f"{r.got or 'no match'} |"
                for r in group
            ]
            lines.append("")
    return "\n".join(lines), regressed


def claude_resolver() -> Resolve:  # pragma: no cover - calls Claude
    """The live matcher, without match memory (it judges Claude alone)."""
    # pylint: disable=import-outside-toplevel
    import anthropic

    from wicked_sorted.agents.item_matcher import match_item

    client = anthropic.Anthropic()

    def resolve(text: str) -> Optional[str]:
        return match_item(client, text).match

    return resolve


def main(argv: Optional[list[str]] = None) -> int:  # pragma: no cover - live run
    """Runs every case and writes the report; 1 if anything regressed."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--update", action="store_true", help="rewrite the baseline")
    args = parser.parse_args(argv)
    cases = json.loads(CASES.read_text(encoding="utf-8"))["cases"]
    before = set(json.loads(BASELINE.read_text(encoding="utf-8"))["passing"])
    resolve = claude_resolver()
    results = [run_case(c["text"], c["expect"], resolve) for c in cases]
    text, regressed = report(results, before)
    REPORT.write_text(text + "\n", encoding="utf-8")
    print(text)
    if args.update or regressed:
        passing = sorted(r.text for r in results if r.passed)
        BASELINE.write_text(
            json.dumps({"passing": passing}, indent=2) + "\n", encoding="utf-8"
        )
    return 1 if regressed else 0


if __name__ == "__main__":
    sys.exit(main())
