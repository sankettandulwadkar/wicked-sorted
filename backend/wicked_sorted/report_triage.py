"""Report triage: groups recent reports and proposes rules fixes for review.

Runs daily in GitHub Actions (.github/workflows/report-triage.yml), reading the
Reports table through a read-only AWS role. Claude reads the grouped reports
with the rules pack and proposes small edits to the rules JSON; the workflow
runs the rules tests and opens a pull request for Sanket. It never merges.

The repo is public, so the pull request carries only counts, items, places and
Claude's reasons. People's notes go to Claude to help it judge, but are never
written into the pull request, the job summary or the logs.
"""

from collections import Counter
from datetime import date
from datetime import timedelta
import json
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

import anthropic
from pydantic import BaseModel
from pydantic import Field

from wicked_sorted.skills.rules_pack import RULES_DIR

MODEL = "claude-opus-5-5"
RULES_ROOT = RULES_DIR.parent  # backend/rules
GROUP_FIELDS = ("town", "item", "verdict", "reason", "place", "address")

PROMPT = """You are triaging reports from a Massachusetts recycling app. People
tapped "Was this right?" and said an answer was wrong. Below are yesterday's
reports grouped by what the card showed, and the rules files they came from.

Propose the smallest edits to the rules JSON that would fix real mistakes:
for example, adding a missing name to a category's "names", correcting a
"prep" or "stream", or fixing a town's instruction. Only propose an edit when
the reports and your own knowledge of Massachusetts rules both support it.
Many reports are mistakes by the person; then propose nothing for them.

Each edit replaces the value at a JSON Pointer in one file (for example
file "ma/state.json", pointer "/categories/aluminum_can/names"). Give the full
new value as JSON text. Only change values that already exist.

Write every reason in plain English for the maintainer. Never quote or
paraphrase people's notes, and never include names, addresses of homes, phone
numbers or other personal details: the pull request is public.

Reports:
{groups}

Rules files:
{files}"""


class Edit(BaseModel):
    """One proposed change to a rules file."""

    file: str = Field(description="Path under backend/rules, e.g. ma/state.json")
    pointer: str = Field(description="JSON Pointer to an existing value")
    value: str = Field(description="The full new value, as JSON text")
    why: str = Field(description="One or two plain sentences, no personal details")


class Triage(BaseModel):
    """Claude's answer: a short summary and the edits it proposes."""

    summary: str
    edits: list[Edit] = Field(default_factory=list)


Ask = Callable[[str], Optional[Triage]]


def recent(
    reports: Iterable[dict[str, Any]], today: date, days: int = 1
) -> list[dict[str, Any]]:
    """Reports from the last few days, not counting today."""
    first = (today - timedelta(days=days)).isoformat()
    return [r for r in reports if first <= r.get("day", "") < today.isoformat()]


def group(reports: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Groups reports by what the card showed; biggest groups first."""
    groups: dict[tuple[str, ...], dict[str, Any]] = {}
    for report in reports:
        fields = tuple(str(report.get(f, "")) for f in GROUP_FIELDS)
        entry = groups.setdefault(
            fields,
            {
                **dict(zip(GROUP_FIELDS, fields)),
                "rule_ids": sorted(report.get("rule_ids") or []),
                "count": 0,
                "notes": [],
            },
        )
        entry["count"] += 1
        if report.get("note"):
            entry["notes"].append(report["note"])
    return sorted(groups.values(), key=lambda g: (-g["count"], g["item"]))


def _files_for(groups: list[dict[str, Any]]) -> dict[str, str]:
    files = {"ma/state.json": (RULES_ROOT / "ma/state.json").read_text()}
    for town in {g["town"].lower() for g in groups}:
        path = RULES_ROOT / "ma" / "towns" / f"{town}.json"
        if path.exists():
            files[f"ma/towns/{town}.json"] = path.read_text()
    return files


def prompt_for(groups: list[dict[str, Any]]) -> str:
    """The prompt: grouped reports (notes included) and the rules files."""
    files = _files_for(groups)
    return PROMPT.format(
        groups=json.dumps(groups, indent=1, ensure_ascii=False),
        files="\n\n".join(f"--- {name}\n{text}" for name, text in files.items()),
    )


def ask_claude(client: anthropic.Anthropic, prompt: str) -> Optional[Triage]:
    """Asks Claude for the triage; None if it couldn't answer."""
    try:
        response = client.messages.parse(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": "high"},
            output_format=Triage,
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.APIError:
        return None
    parsed: Any = response.parsed_output
    if response.stop_reason != "end_turn" or not isinstance(parsed, Triage):
        return None
    return parsed


def _parent(document: Any, pointer: str) -> tuple[Any, str]:
    parts = [p.replace("~1", "/").replace("~0", "~") for p in pointer.split("/")[1:]]
    if not parts:
        raise ValueError("empty pointer")
    node = document
    for part in parts[:-1]:
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node, parts[-1]


def apply(edit: Edit, root: Path = RULES_ROOT) -> bool:
    """Applies one edit if it's safe: a rules file, an existing value, same type."""
    path = (root / edit.file).resolve()
    if root.resolve() not in path.parents or path.suffix != ".json":
        return False
    if not path.exists():
        return False
    try:
        document = json.loads(path.read_text())
        value = json.loads(edit.value)
        parent, last = _parent(document, edit.pointer)
        key: Any = int(last) if isinstance(parent, list) else last
        old = parent[key]
    except (ValueError, KeyError, IndexError, TypeError):
        return False
    if type(old) is not type(value) or old == value:
        return False
    parent[key] = value
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
    return True


def pull_request_body(
    groups: list[dict[str, Any]], answer: Optional[Triage], applied: list[Edit]
) -> str:
    """Markdown for the pull request: no notes, nothing personal."""
    reasons = Counter(g["reason"] for g in groups for _ in range(g["count"]))
    lines = [
        "Daily report triage. Review each change; close this to keep the old rules.",
        "",
        f"**{sum(reasons.values())} reports**: "
        + ", ".join(f"{n} {reason.replace('_', ' ')}" for reason, n in reasons.items()),
        "",
        "| Town | Item | Answer shown | Reason | Place | Reports |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for g in groups:
        cells = [g["town"], g["item"], g["verdict"], g["reason"], g["place"]]
        cells = [c.replace("|", "/") for c in cells]
        lines.append("| " + " | ".join(cells) + f" | {g['count']} |")
    if answer:
        lines += ["", "## Claude's read", "", answer.summary.strip()]
    if applied:
        lines += ["", "## Proposed changes", ""]
        lines += [f"- `{e.file}` `{e.pointer}`: {e.why.strip()}" for e in applied]
    return "\n".join(lines) + "\n"


def triage(
    reports: list[dict[str, Any]], ask: Ask, root: Path = RULES_ROOT
) -> tuple[list[Edit], str]:
    """Groups the reports, asks Claude and applies the safe edits.

    Returns the applied edits and the pull request body.
    """
    groups = group(reports)
    if not groups:
        return [], ""
    answer = ask(prompt_for(groups))
    applied = [e for e in (answer.edits if answer else []) if apply(e, root)]
    return applied, pull_request_body(groups, answer, applied)
