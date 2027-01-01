"""The Dell sheet's rows come from the repo, and a forgotten twin is named (IMP-268)."""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import dell_sheet
finally:
    sys.path.pop(0)

COMPONENTS = json.loads((ROOT / "components.json").read_text(encoding="utf-8"))["components"]
COVERAGE = json.loads((ROOT / "dell_coverage.json").read_text(encoding="utf-8"))["twins"]


def test_every_working_dell_twin_says_what_it_covers():
    assert dell_sheet.missing(COMPONENTS, COVERAGE) == []
    for name, entry in COVERAGE.items():
        assert entry["covers"] and all(c.strip() for c in entry["covers"]) and entry["kind"].strip(), name


def test_a_twin_left_out_is_named():
    short = {n: e for n, e in COVERAGE.items() if n != "DellPowerStore"}
    assert dell_sheet.missing(COMPONENTS, short) == ["DellPowerStore: a working Dell twin with no entry in dell_coverage.json"]


def test_the_comparison_finds_what_differs_and_nothing_else():
    ours = dell_sheet.rows(COMPONENTS, COVERAGE)
    sheet = [dell_sheet.HEAD, *[list(r) for r in ours]]
    assert dell_sheet.differences(ours, sheet) == []
    gone = sheet.pop(3)
    sheet[1][1] = "something else"
    sheet.append(["DellNoSuchTwin", "x", "Hardware", "server"])
    found = dell_sheet.differences(ours, sheet)
    assert len(found) == 3
    assert f"{gone[0]}: missing from the sheet" in found and any(f.startswith(f"{sheet[1][0]}: What it covers") for f in found)
