"""The ``silent-wrong-answer`` scenario (TI-038): a computer that keeps
sending wrong commands, under each arbiting rule and under none."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.wrongoutput as module
from app.anatomy import ANATOMY
from app.leveling import variant_for
from app.main import app as api
from app.wrongoutput import (
    LANE_MARGIN_MM,
    NO_RULE,
    RULES,
    SCENARIO,
    SCENARIO_ID,
    drift_millimetres,
    lane_edge_ms,
    simulate_wrong_output,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

CLIENT = TestClient(api)
LOCATING = [r for r in RULES if r != NO_RULE]


def _phases(rule):
    tail = ["decide", "mrm", "stopped"] if RULES[rule].locates else ["fallback", "stopped"]
    return ["cruise", "wrong-output", "disagree", *tail]


@pytest.mark.parametrize("rule", list(RULES))
def test_trace_invariants(rule):
    assert_trace_invariants(
        simulate_wrong_output(rule), TraceProfile(phases=_phases(rule), anatomy=ANATOMY)
    )
    assert_deterministic(lambda: simulate_wrong_output(rule))


def test_the_module_is_pure():
    assert_engine_is_pure(module)


@pytest.mark.parametrize("rule", list(RULES))
def test_drift_is_half_a_t_squared_on_every_step(rule):
    for s in simulate_wrong_output(rule):
        assert s.command_error_mm == 2_000 * s.disagree_ms**2 // 2_000_000, s.step
        assert s.peak_offset_mm >= s.command_error_mm


def test_the_lane_edge_is_reached_at_894_ms():
    assert LANE_MARGIN_MM == 800 and lane_edge_ms() == 894
    assert drift_millimetres(894) <= 800 < drift_millimetres(895)
    assert (drift_millimetres(500), drift_millimetres(1_000)) == (250, 1_000)


@pytest.mark.parametrize("rule", list(RULES))
def test_the_wrong_computer_keeps_its_heartbeat(rule):
    for s in simulate_wrong_output(rule):
        assert s.heartbeats == [True, True]
        assert s.safe_controllers == (2 if s.phase == "cruise" else 1)
        if s.phase in ("wrong-output", "disagree"):
            assert not s.failed_regions and not s.fault_located and s.authority == "a"
            assert "crosscheck" in s.active_regions


def test_with_no_rule_authority_never_moves_on_an_accusation():
    trace = simulate_wrong_output(NO_RULE)
    assert all(s.authority != "b" and s.authority_ms_b == 0 for s in trace)
    assert not any(s.fault_located or s.failed_regions for s in trace)
    assert [s.authority for s in trace] == ["a", "a", "a", "vehicle", "vehicle"]


def test_the_offsets():
    last = {r: simulate_wrong_output(r)[-1] for r in RULES}
    assert {r: (s.disagree_ms, s.command_error_mm, s.peak_offset_mm) for r, s in last.items()} == {
        "none": (200, 40, 1_290),
        "self-check": (100, 10, 20),
        "plausibility": (520, 270, 540),
        "third-voter": (170, 28, 57),
    }
    assert last[NO_RULE].peak_offset_mm > LANE_MARGIN_MM
    assert all(last[r].peak_offset_mm < LANE_MARGIN_MM for r in LOCATING)


def test_each_rule_has_its_own_time_and_its_own_blind_spot():
    assert len({RULES[r].detect_ms for r in LOCATING}) == 3
    assert len({r.cannot_catch for r in RULES.values()}) == len(RULES)


@pytest.mark.parametrize("rule", list(RULES))
def test_the_ledger_closes_and_the_counters_stay_zero(rule):
    for s in simulate_wrong_output(rule):
        assert (
            s.authority_ms_a + s.authority_ms_b + s.authority_ms_held
            + s.authority_ms_nobody + s.authority_ms_vehicle
        ) == s.elapsed_ms
        assert s.seconds_without_a_safe_controller == 0
        assert s.single_points_of_failure == 0


@pytest.mark.parametrize("rule", list(RULES))
def test_the_endpoint_serves_each_rule(rule):
    body = CLIENT.get(f"/api/drive?scenario={SCENARIO_ID}&rule={rule}").json()
    assert body["rule"] == rule and body["laneEdgeMs"] == 894
    assert [s["phase"] for s in body["trace"]] == _phases(rule)
    assert [r["id"] for r in body["rules"]] == list(RULES)
    assert_viz(body)


def test_no_rule_parameter_means_no_rule():
    assert CLIENT.get(f"/api/drive?scenario={SCENARIO_ID}").json()["rule"] == NO_RULE
    assert SCENARIO_ID in [s["id"] for s in CLIENT.get("/api/scenarios").json()]


def test_unknown_rules_and_misplaced_rules_are_404():
    assert CLIENT.get(f"/api/drive?scenario={SCENARIO_ID}&rule=coin-toss").status_code == 404
    assert CLIENT.get("/api/drive?rule=self-check").status_code == 404
    assert CLIENT.get("/api/drive?scenario=no-such-thing").status_code == 404


def test_the_copy_says_nvidia_publishes_no_mechanism():
    assert "Neither says how two computers that disagree decide" in SCENARIO.basis
    assert "not a claim that Hyperion cannot" in SCENARIO.basis
    cross = next(r for r in ANATOMY.regions if r.id == "crosscheck")
    assert "Detecting disagreement is not locating the fault" in cross.description


@pytest.mark.parametrize("rule", list(RULES))
def test_step_prose_is_leveled_at_five_levels(rule):
    for s in simulate_wrong_output(rule)[1:]:
        texts = [variant_for(s.description, n) for n in (1, 2, 3, 4, 5)]
        assert len(set(texts)) == 5, (rule, s.step)
        assert len(texts[0]) > len(texts[4])
