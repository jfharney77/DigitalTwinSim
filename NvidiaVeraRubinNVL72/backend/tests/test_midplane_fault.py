"""The midplane-fault scenario (TI-082, app/scenarios.py): the assembly every
module mates to is replaced, and the whole tray pays for it.

The happy path is pinned byte-identical in ``test_scenarios.py`` and by the
golden store; this file only looks at the new trace and its comparison.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.anatomy import ANATOMY, INTERNAL, MODULE_IDS, PARTS, cables_in, hoses_in
from app.engine import service_seconds, simulate
from app.leveling import resolve
from app.main import app
from app.scenarios import (
    MIDPLANE_ID,
    MIDPLANE_PHASE_ORDER,
    MIDPLANE_SCENARIO,
    assembly_service_seconds,
    comparison,
    comparison_note,
    simulate_midplane_fault,
)
from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants

PROFILE = TraceProfile(phases=MIDPLANE_PHASE_ORDER, anatomy=ANATOMY)


def _phase(name: str):
    return next(s for s in simulate_midplane_fault() if s.phase == name)


def test_trace_invariants():
    assert_trace_invariants(simulate_midplane_fault(), PROFILE)
    assert_deterministic(simulate_midplane_fault)
    assert [s.phase for s in simulate_midplane_fault()] == MIDPLANE_PHASE_ORDER


def test_no_cable_or_hose_appears_on_any_step():
    by_id = {c.id: c for c in INTERNAL}
    for s in simulate_midplane_fault():
        inside = [by_id[i] for i in s.mated_connections if i in by_id]
        assert s.internal_cables_in_tray == sum(cables_in(c, "midplane") for c in inside) == 0
        assert s.internal_hoses_in_tray == sum(hoses_in(c, "midplane") for c in inside) == 0
        assert s.internal_mates == len(inside)


def test_parts_fall_to_zero_and_return_to_six():
    assert [s.parts_seated for s in simulate_midplane_fault()] == [6, 6, 1, 0, 6, 6, 6]
    assert PARTS == 6


def test_ten_joins_are_remade_and_unverified_until_the_test():
    before, repop, test = _phase("drain"), _phase("repopulate"), _phase("retest")
    assert repop.mates_made_total - before.mates_made_total == 10
    assert repop.mates_disturbed == 10 == len(INTERNAL)
    assert len(repop.unverified_mates) == 10
    assert test.unverified_mates == [] and test.tray_tested


def test_the_tray_is_never_in_service_with_an_unverified_mate():
    for s in simulate_midplane_fault():
        if s.tray_serving or s.tray_in_rack and s.phase == "return":
            assert not s.unverified_mates and s.tray_tested, s.phase
        if s.unverified_mates:
            assert not s.tray_serving and not s.tray_in_rack, s.phase
    assert [s.phase for s in simulate_midplane_fault() if s.tray_serving] == ["return"]


def test_the_hands_on_time_is_twelve_moves():
    assert assembly_service_seconds("midplane") == 12 * 20 == 240
    assert assembly_service_seconds("cabled") == 2 * 140 == 280
    end = simulate_midplane_fault()[-1]
    assert (end.service_seconds, end.cf_service_seconds) == (240, 280)
    assert (end.cf_cables_disturbed, end.cf_hoses_disturbed) == (1, 0)
    times = [s.service_seconds for s in simulate_midplane_fault()]
    assert times == sorted(times)


def test_the_rack_and_faceplate_joins_leave_and_come_back():
    run = next(s for s in simulate() if s.phase == "run")
    for name in ("drain", "return"):
        s = _phase(name)
        assert (s.edge_mates, s.faceplate_cables) == (run.edge_mates, run.faceplate_cables)
        assert sorted(s.mated_connections) == sorted(run.mated_connections)
    for name in ("remove", "strip", "swap-assembly", "repopulate", "retest"):
        assert (_phase(name).edge_mates, _phase(name).faceplate_cables) == (0, 0)


def test_the_comparison_is_counted_and_the_result_is_mixed():
    rows = {(r.fault, r.design): r for r in comparison()}
    assert len(rows) == 4
    bay, bay_cabled = rows["bay-module", "midplane"], rows["bay-module", "cabled"]
    mine, one_cable = rows["assembly", "midplane"], rows["assembly", "cabled"]
    assert (bay.hands_on_seconds, bay.joins_disturbed, bay.liquid_joins_opened) == (40, 2, 1)
    assert bay_cabled.hands_on_seconds == service_seconds("bay-left", "cabled", 2) == 980
    assert (mine.hands_on_seconds, mine.joins_disturbed, mine.liquid_joins_opened) == (240, 10, 5)
    assert mine.liquid_joins_opened == len(MODULE_IDS)
    assert (one_cable.hands_on_seconds, one_cable.joins_disturbed, one_cable.liquid_joins_opened) == (280, 1, 0)
    # Mixed: fewer hands-on seconds, ten times the joins.
    assert mine.hands_on_seconds < one_cable.hands_on_seconds
    assert mine.joins_disturbed == 10 * one_cable.joins_disturbed


def test_the_assumption_is_stated_in_the_first_step_and_the_basis():
    first = simulate_midplane_fault()[0].description
    assert "one field-replaceable unit" in first
    assert "one piece" in resolve(first, 1)
    assert "Assumed" in MIDPLANE_SCENARIO.basis and "published no service procedure" in MIDPLANE_SCENARIO.basis
    assert "single cable" in comparison_note()


def test_the_prose_is_leveled():
    for text in [s.description for s in simulate_midplane_fault()] + [comparison_note()]:
        novice, standard, expert = (resolve(text, n) for n in (1, 3, 5))
        assert len({novice, standard, expert}) == 3
        assert len(novice) > len(expert)


def test_the_endpoint():
    client = TestClient(app)
    for level in (1, 3, 5):
        r = client.get(f"/api/assemble?scenario={MIDPLANE_ID}&level={level}")
        assert r.status_code == 200
        body = r.json()
        assert [s["phase"] for s in body["trace"]] == MIDPLANE_PHASE_ORDER
        assert len(body["comparison"]) == 4 and body["comparisonNote"]
    assert "comparison" not in client.get("/api/assemble").json()
