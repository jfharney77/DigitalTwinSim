"""The root CLAUDE.md is loaded into every session, so it has a line budget.

Per-component guidance lives in ``<Component>/CLAUDE.md`` and the long
cross-cutting sections in ``docs/CLAUDE_REFERENCE.md``. A section that grows
back into the root file fails here.
"""

from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
BUDGET = 320


def test_the_root_file_is_within_its_budget():
    lines = (ROOT / "CLAUDE.md").read_text().count("\n")
    assert lines <= BUDGET, f"CLAUDE.md is {lines} lines; move detail to a component's CLAUDE.md"


def test_the_root_file_says_where_the_rest_went():
    text = (ROOT / "CLAUDE.md").read_text()
    assert "docs/CLAUDE_REFERENCE.md" in text
    assert (ROOT / "docs" / "CLAUDE_REFERENCE.md").exists()
    assert (ROOT / "GPU" / "CLAUDE.md").exists()
