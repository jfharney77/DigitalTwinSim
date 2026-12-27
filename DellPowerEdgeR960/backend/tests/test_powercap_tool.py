"""The backend's cap tables against ``tools/r960_cap_tables.py`` (DCI-253).

The tool imports neither this app nor ``twinkit`` and uses another method
(a ternary search over the hot socket's watts and a lattice search, where the
backend bisects on the service level), so agreement here is two derivations
meeting, not one checked against itself.
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest

from app import powercap

REPO = Path(__file__).resolve().parents[3]
TOOL = REPO / "tools" / "r960_cap_tables.py"
_spec = importlib.util.spec_from_file_location("r960_cap_tables", TOOL)
ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ref)

TABLES = ref.tables()


def test_the_tool_shares_no_code_with_the_backend():
    tree = ast.parse(TOOL.read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "json", "sys"}


def test_the_constants_were_typed_the_same_twice():
    c = TABLES["constants"]
    assert (c["ps"], c["d"], c["xmin"], c["a"]) == (
        powercap.STATIC_W, powercap.DYNAMIC_W, powercap.CLOCK_FLOOR, powercap.COMPUTE_SHARE)
    assert c["mInterleaved"] == pytest.approx(powercap.MEMORY_SHARE_INTERLEAVED, abs=1e-12)
    assert c["hot"] == powercap.HOT_LOAD
    assert (c["full"], c["floor"]) == pytest.approx((powercap.FULL_W, powercap.FLOOR_W))


def test_the_even_table_agrees():
    for mine, theirs in zip(powercap.even_table(), TABLES["even"], strict=True):
        assert mine.cap_watts == theirs["cap"]
        assert mine.clock_fraction == pytest.approx(theirs["clock"], abs=1e-3)
        assert mine.aware_rate == pytest.approx(theirs["aware"], abs=1e-3)
        assert mine.interleaved_rate == pytest.approx(theirs["interleaved"], abs=1e-3)
        assert mine.interleaved_of_own_full == pytest.approx(theirs["interleavedOfOwnFull"], abs=1e-3)


def test_the_hot_table_agrees():
    for mine, theirs in zip(powercap.hot_table(), TABLES["hot"], strict=True):
        assert mine.cap_watts == theirs["cap"]
        assert mine.even_service == pytest.approx(theirs["even"], abs=1e-3)
        assert mine.by_load_service == pytest.approx(theirs["byLoad"], abs=1e-3)
        assert mine.by_load_watts == pytest.approx(theirs["watts"], abs=0.1)
        assert mine.by_load_watts_used == pytest.approx(theirs["used"], abs=0.2)
        assert mine.gain_percent == pytest.approx(theirs["gainPercent"], abs=0.06)


@pytest.mark.parametrize("cap", range(470, 1401, 15))
def test_both_policies_agree_at_caps_neither_table_lists(cap):
    theirs = ref.hot_row(float(cap))
    even = powercap.split(cap, "even", "hot-shard", "numa-aware")
    best = powercap.split(cap, "by-load", "hot-shard", "numa-aware")
    assert even.service == pytest.approx(theirs["even"], abs=1e-6)
    assert best.service == pytest.approx(theirs["byLoad"], abs=1e-6)
    assert best.watts_used == pytest.approx(theirs["used"], abs=0.01)


def test_the_hold_point_agrees():
    assert TABLES["hold"] == pytest.approx(powercap.hold_watts(), abs=1e-6)


def test_the_tools_lattice_search_finds_nothing_above_the_equal_split():
    for cap, (best_sum, best_min) in TABLES["equalSplit"].items():
        assert best_sum == pytest.approx(1.0, abs=1e-12), cap
        assert best_min == pytest.approx(1.0, abs=1e-12), cap


def test_the_sensitivity_sweep_agrees():
    mine = powercap.sensitivity()
    for row, theirs in zip(mine.rows, TABLES["sensitivity"], strict=True):
        assert row.dynamic_to_static == theirs["ratio"]
        assert row.clock_fraction == pytest.approx(theirs["clock"], abs=1e-4)
        assert row.cost_percent == pytest.approx(theirs["costPercent"], abs=0.06)
        assert row.compute_share_at_five_percent == pytest.approx(theirs["at5"], abs=1e-3)
        assert row.compute_share_at_fifteen_percent is None and theirs["at15"] is None
    lo, hi = TABLES["sweepCostPercent"]
    assert (round(lo, 1), round(hi, 1)) == (3.1, 14.4)
