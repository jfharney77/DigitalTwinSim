"""The phase-balance planner (DCI-069), checked against the spec's worked
frontiers, against an independent brute-force search, and against the engine:
a rung applied as ``move-load`` events must produce the figures the rung
quoted."""

from __future__ import annotations

import ast
import cmath
import itertools
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import planner as planner_module
from app.constants import value as C
from app.engine import simulate
from app.main import app
from app.models import RackConfig, RackLoad, Scenario, SimEvent
from app.planner import plan, plan_response, planning_watts
from app.presets import (
    BALANCED,
    CONFIG_PRESETS,
    GUIDED_SCENARIOS,
    HEAVY_PHASE,
    LOPSIDED,
)

client = TestClient(app)
VOLTS_PF = C("phase_voltage_v") * C("power_factor")
LINE_PCT = 100.0 * C("breaker_continuous_fraction")


def frontier(config, events=()):
    return [
        (len(r.moves), r.neutral_amps, r.worst_phase_pct, r.feasible)
        for r in plan(config, list(events))
    ]


def rack(*specs, breaker=16) -> RackConfig:
    loads = [RackLoad(label=f"S{i + 1}", power_w=w, phase=p) for i, (w, p) in enumerate(specs)]
    while len(loads) < 8:
        loads.append(RackLoad(label=f"Empty {len(loads) + 1}", power_w=0, phase="C"))
    return RackConfig(loads=loads, breaker_amps=breaker)


# --- The spec's worked frontiers ---------------------------------------------

def test_the_constants_the_table_was_computed_from():
    assert (C("phase_voltage_v"), C("power_factor")) == (230, 0.98)
    assert C("breaker_continuous_fraction") == 0.80
    r = plan_response(HEAVY_PHASE, [])
    assert r.line_amps == 12.8
    assert abs(r.line_w - 2885.1) < 0.05      # 12.8 A x 230 V x 0.98
    assert abs(r.ceiling_w - 3 * 2885.12) < 0.1


def test_heavy_phase_frontier():
    """Four 800 W servers on A: over the line as it stands, one move clears
    it, two moves reach 3.55 A, and nothing does better: four equal loads on
    three phases leave one phase doubled."""
    assert frontier(HEAVY_PHASE) == [
        (0, 14.2, 88.7, False),
        (1, 9.39, 66.5, True),
        (2, 3.55, 44.4, True),
    ]


def test_lopsided_frontier():
    assert frontier(LOPSIDED) == [
        (0, 8.87, 55.5, True),
        (1, 6.40, 44.4, True),
        (2, 3.55, 33.3, True),
        (3, 1.93, 25.0, True),
        (4, 0.44, 19.4, True),
    ]


def test_balanced_is_already_at_its_floor():
    assert frontier(BALANCED) == [(0, 0.44, 19.4, True)]


def test_exactly_five_moves_is_worse_than_at_most_five_on_lopsided():
    """Why the rungs are 'at most m': the best plan that moves exactly five
    of LOPSIDED's servers reaches 1.93 A, worse than the four-move 0.44 A."""
    watts = [ld.power_w for ld in LOPSIDED.loads]
    live = [i for i, w in enumerate(watts) if w > 0]
    best = min(
        _neutral([sum(w for w, p in zip(watts, a) if p == ph) / VOLTS_PF for ph in "ABC"])
        for a in itertools.product("ABC", repeat=8)
        if sum(1 for i in live if a[i] != "A") == 5
        and all(a[i] == LOPSIDED.loads[i].phase for i in range(8) if i not in live)
    )
    assert round(best, 2) == 1.93


# --- Against an independent search --------------------------------------------

def _neutral(amps) -> float:
    """The phasor sum the long way; shares no code with the engine."""
    return abs(
        amps[0]
        + amps[1] * cmath.exp(-2j * math.pi / 3)
        + amps[2] * cmath.exp(+2j * math.pi / 3)
    )


def brute_force(config: RackConfig, events) -> dict[int, float]:
    """Smallest feasible neutral for each exact move count, by its own loop."""
    watts = planning_watts(config, list(events))
    start = [ld.phase for ld in config.loads]
    out: dict[int, float] = {}
    for a in itertools.product("ABC", repeat=8):
        amps = [sum(w for w, p in zip(watts, a) if p == ph) / VOLTS_PF for ph in "ABC"]
        if 100.0 * max(amps) / config.breaker_amps > LINE_PCT + 1e-9:
            continue
        m = sum(1 for i in range(8) if a[i] != start[i] and watts[i] > 0)
        n = _neutral(amps)
        if m not in out or n < out[m]:
            out[m] = n
    return out


def shipped() -> dict[str, Scenario]:
    runs = {f"preset:{p.id}": Scenario(config=p.config) for p in CONFIG_PRESETS}
    runs |= {f"guided:{g.id}": g.scenario for g in GUIDED_SCENARIOS}
    runs["uneven"] = Scenario(config=rack(
        (1900, "A"), (1100, "A"), (700, "B"), (650, "A"), (300, "C"), (250, "A"),
        (120, "B"), (0, "A"),
    ))
    return runs


@pytest.mark.parametrize("name", sorted(shipped()))
def test_every_rung_is_the_brute_force_optimum(name):
    sc = shipped()[name]
    exact = brute_force(sc.config, sc.events)
    rungs = plan(sc.config, sc.events)
    assert rungs[0].moves == []
    for r in rungs[1:]:
        m = len(r.moves)
        best_up_to = min(v for k, v in exact.items() if k <= m)
        assert abs(r.neutral_amps - best_up_to) <= 0.005 + 1e-9, (name, m)
        assert r.feasible and r.worst_phase_pct <= LINE_PCT + 0.05
    # The last rung is the floor: no number of moves does better.
    if exact:
        floor = min(exact.values())
        last = rungs[-1]
        assert last.feasible and abs(last.neutral_amps - floor) <= 0.005 + 1e-9, name
    # Strictly improving after the first feasible rung, and strictly more moves.
    feasible = [r for r in rungs if r.feasible]
    for a, b in zip(feasible, feasible[1:]):
        assert b.neutral_amps < a.neutral_amps or not a.feasible
        assert len(b.moves) > len(a.moves)


# --- Against the engine --------------------------------------------------------

def _apply(sc: Scenario, moves, at_s: int) -> Scenario:
    return sc.model_copy(update={"events": list(sc.events) + [
        SimEvent(at_s=at_s, action="move-load", index=i, phase=to)
        for i, _, to in moves
    ]})


@pytest.mark.parametrize("preset", ["lopsided", "heavy-phase", "balanced", "old-batteries"])
def test_applying_a_rung_gives_the_rungs_figures_at_the_next_tick(preset):
    """Every rung, applied as move-load events at t = 30 s, yields a trace
    whose neutral and fullest phase at t = 31 s are the rung's own figures,
    and whose total watts did not change."""
    config = next(p.config for p in CONFIG_PRESETS if p.id == preset)
    base = Scenario(config=config, duration_s=60)
    before, _, _ = simulate(base)
    for rung in plan(config, []):
        trace, _, _ = simulate(_apply(base, rung.moves, 30))
        s = trace[31]
        assert s.neutral_amps == rung.neutral_amps, (preset, rung.moves)
        assert max(s.phase_a_pct, s.phase_b_pct, s.phase_c_pct) == rung.worst_phase_pct
        assert not s.tripped_phases
        assert s.pdu_input_w == before[31].pdu_input_w
        assert abs(s.phase_a_w + s.phase_b_w + s.phase_c_w - sum(
            ld.power_w for ld in config.loads)) < 1e-6
        # Every move names the phase the slot is really on.
        for i, frm, to in rung.moves:
            assert config.loads[i].phase == frm and frm != to
            assert config.loads[i].power_w > 0


def test_a_plan_is_feasible_at_the_scenarios_peak_not_only_at_tick_zero():
    """breaker-math raises four servers from 800 W to 1,200 W at t = 120 s.
    A plan made at t = 0 from the 800 W figures (one move) would be over the
    line after the surge; the planner plans the 1,200 W rack and needs two."""
    g = next(g for g in GUIDED_SCENARIOS if g.id == "breaker-math")
    sc = g.scenario
    assert planning_watts(sc.config, sc.events)[:4] == [1200.0] * 4
    resp = plan_response(sc.config, sc.events)
    assert resp.uses_peak and resp.peak_total_w == 4800.0
    rungs = resp.rungs
    assert [(len(r.moves), r.feasible) for r in rungs] == [(0, False), (2, True)]
    assert (rungs[1].neutral_amps, rungs[1].worst_phase_pct) == (5.32, 66.5)

    trace, _, summary = simulate(_apply(sc, rungs[1].moves, 0))
    assert summary.tripped_phases == []
    for s in trace:
        assert max(s.phase_a_pct, s.phase_b_pct, s.phase_c_pct) <= LINE_PCT
    after = trace[121]
    assert after.neutral_amps == rungs[1].neutral_amps
    assert max(after.phase_a_pct, after.phase_b_pct, after.phase_c_pct) == 66.5

    # The plan from tick-zero watts alone is not enough: it trips nothing at
    # t = 0 and is over the line once the surge lands.
    naive = plan(sc.config, [])
    assert len(naive[1].moves) == 1
    surged, _, _ = simulate(_apply(sc, naive[1].moves, 0))
    assert max(surged[121].phase_a_pct, surged[121].phase_b_pct,
               surged[121].phase_c_pct) > LINE_PCT


def test_a_set_load_that_lowers_a_slot_does_not_lower_its_planning_watts():
    cfg = rack((800, "A"), (800, "A"))
    ev = [SimEvent(at_s=10, action="set-load", index=0, value=100),
          SimEvent(at_s=20, action="set-load", index=7, value=500),
          SimEvent(at_s=30, action="move-load", index=1, phase="B")]
    assert planning_watts(cfg, ev) == [800, 800, 0, 0, 0, 0, 0, 500]


# --- No plan at all -------------------------------------------------------------

def test_a_rack_above_three_times_the_line_has_no_plan_and_says_so():
    """Three phases at the line carry 3 x 2,885 W = 8,655 W on 16 A
    breakers. Five 1,800 W servers are 9,000 W: nothing fits."""
    cfg = rack(*[(1800, "A")] * 5)
    resp = plan_response(cfg, [])
    assert resp.peak_total_w == 9000.0 > resp.ceiling_w
    assert not resp.any_feasible
    assert [(r.moves, r.feasible) for r in resp.rungs] == [([], False)]


def test_under_the_ceiling_is_not_enough_when_the_loads_do_not_split():
    """Four 2,000 W servers are 8,000 W, under the 8,655 W ceiling, and
    still no assignment fits: two of them must share a phase."""
    resp = plan_response(rack(*[(2000, "A")] * 4), [])
    assert resp.peak_total_w < resp.ceiling_w and not resp.any_feasible


def test_a_bigger_breaker_moves_the_line():
    resp = plan_response(rack(*[(2000, "A")] * 4, breaker=32), [])
    assert resp.any_feasible and resp.line_amps == 25.6


# --- Determinism and tie-breaks ---------------------------------------------------

def test_ties_go_to_the_move_list_that_sorts_first():
    """HEAVY_PHASE has four identical servers, so many plans tie. The rule
    picks the lowest slots, and B before C."""
    rungs = plan(HEAVY_PHASE, [])
    assert rungs[1].moves == [(0, "A", "B")]
    assert rungs[2].moves == [(0, "A", "B"), (1, "A", "C")]


def test_the_plan_is_deterministic():
    for sc in shipped().values():
        a = plan_response(sc.config, sc.events).model_dump()
        b = plan_response(sc.config.model_copy(deep=True), list(sc.events)).model_dump()
        assert a == b


def test_empty_slots_are_never_moved():
    for sc in shipped().values():
        watts = planning_watts(sc.config, sc.events)
        for r in plan(sc.config, sc.events):
            assert all(watts[i] > 0 for i, _, _ in r.moves)


def test_the_planner_is_pure():
    """Same rule as the engine: nothing imported but typing-level helpers,
    itertools, twinkit's model base and this package."""
    tree = ast.parse(Path(planner_module.__file__).read_text(encoding="utf-8"))
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            roots.add("." if node.level else (node.module or "").split(".")[0])
    assert roots <= {"__future__", "itertools", "twinkit", "."}, roots


# --- The route ------------------------------------------------------------------

def test_post_plan_serves_the_ladder():
    body = Scenario(config=HEAVY_PHASE).model_dump(by_alias=True)
    r = client.post("/api/plan", json=body)
    assert r.status_code == 200
    data = r.json()
    assert [len(x["moves"]) for x in data["rungs"]] == [0, 1, 2]
    assert data["rungs"][1] == {
        "moves": [[0, "A", "B"]], "neutralAmps": 9.39,
        "worstPhasePct": 66.5, "feasible": True,
    }
    assert data["anyFeasible"] is True and data["usesPeak"] is False
    assert data["planningWatts"] == [800, 800, 800, 800, 0, 0, 0, 0]


def test_post_plan_rejects_a_rack_that_is_not_eight_slots():
    r = client.post("/api/plan", json={"config": {"loads": []}})
    assert r.status_code == 422


def test_the_guided_scenario_walks_rung_two_then_the_last_rung():
    """plan-the-moves: apply the two-move rung, replan from the new layout,
    apply its last rung, and the neutral reads 8.87, 3.55, 0.44 A."""
    g = next(g for g in GUIDED_SCENARIOS if g.id == "plan-the-moves")
    assert g.scenario.config == LOPSIDED and g.scenario.events == []
    first = plan(LOPSIDED, [])
    two = next(r for r in first if len(r.moves) == 2)
    moved = LOPSIDED.model_copy(deep=True)
    for i, _, to in two.moves:
        moved.loads[i].phase = to
    second = plan(moved, [])
    assert second[0].neutral_amps == 3.55
    assert (len(second[-1].moves), second[-1].neutral_amps) == (2, 0.44)

    sc = _apply(_apply(g.scenario, two.moves, 60), second[-1].moves, 120)
    trace, _, _ = simulate(sc)
    assert [trace[t].neutral_amps for t in (59, 61, 121)] == [8.87, 3.55, 0.44]
    text = " ".join(g.narration)
    assert "8.87" in text and "3.55" in text and "0.44" in text
