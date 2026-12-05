"""Graded labs (docs/LAB_PATTERN.md, future_enhancements/27): the shared
invariants, the reader's-partition trace behind ``POST /api/slice``, and the
MIG facts each lab's lesson depends on staying true."""

from __future__ import annotations

import itertools

from fastapi.testclient import TestClient

import app.labs as labs_module
import app.presets as presets_module
from app.anatomy import ANATOMY, MEMORY_SLICES, PLACEMENTS, PROFILES, SM_SLICES
from app.engine import (
    GPU_UNITS,
    RUN_PHASES,
    place,
    scenario_anatomy,
    scenario_summary,
    simulate,
    simulate_scenario,
)
from app.labs import (
    GAMING_ATTEMPTS,
    LABS,
    REFERENCE_SOLUTIONS,
    grade_scenario,
    measure,
)
from app.leveling import registry
from app.main import app as api
from app.models import Scenario
from app.presets import EXPLAINS
from twinkit.labs import PASS_FLOOR, Lab, grade
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_lab_invariants,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

CLIENT = TestClient(api)
PROFILE = TraceProfile(phases=RUN_PHASES, anatomy=ANATOMY)
NAMES = ["", *PROFILES]

GRID = [
    Scenario(profiles=list(p), demand_units=list(d), memory_gb=[m] * 4)
    for p in itertools.product(("", "1g.10gb", "2g.20gb", "3g.40gb"), repeat=4)
    for d in ((0, 0, 0, 0), (90, 250, 140, 28), (700, 5, 5, 5))
    for m in (8, 35)
]


def _metrics(sc: Scenario) -> dict[str, float]:
    return measure(sc, simulate_scenario(sc), scenario_summary(sc))


def _failed(lab_id: str, sc: Scenario) -> list[str]:
    return [c.id for c in grade_scenario(lab_id, sc).criteria if not c.passed]


# --- the shared invariants ---------------------------------------------------


def test_lab_invariants():
    assert_lab_invariants(
        LABS,
        grade_scenario,
        REFERENCE_SOLUTIONS,
        explain_ids=[e.id for e in EXPLAINS],
        registry=registry(),
        parse_start=Scenario.model_validate,
        gaming_attempts=GAMING_ATTEMPTS,
        module=labs_module,
    )


def test_there_are_three_labs_of_rising_difficulty():
    assert [lab.difficulty for lab in LABS] == [1, 2, 3]


def test_equations_are_the_explain_entries_verbatim():
    by_id = {e.id: e.equation for e in EXPLAINS}
    for lab in LABS:
        for c in lab.criteria:
            assert c.equation == by_id[c.explain_id], (lab.id, c.id)
        if lab.objective is not None:
            assert lab.objective.equation == by_id[lab.objective.explain_id]


def test_the_explain_equations_quote_the_anatomys_own_tables():
    by_id = {e.id: e.equation for e in EXPLAINS}
    assert f"≤ {SM_SLICES}" in by_id["slice-ledger"]
    assert f"≤ {MEMORY_SLICES}" in by_id["slice-ledger"]
    assert PLACEMENTS["2g.20gb"] == (0, 2, 4) and "2g.20gb starts at 0, 2 or 4" in by_id["placement"]
    assert PLACEMENTS["3g.40gb"] == (0, 4) and "3g.40gb at 0 or 4" in by_id["placement"]
    assert PLACEMENTS["4g.40gb"] == (0,) and "4g.40gb at 0" in by_id["placement"]


def test_the_presets_module_is_pure():
    assert_engine_is_pure(presets_module)


def test_every_lab_has_a_zero_load_gaming_attempt():
    for lab in LABS:
        assert "zero load" in GAMING_ATTEMPTS[lab.id], lab.id


def test_every_metric_a_lab_names_is_measured():
    m = _metrics(Scenario())
    for lab in LABS:
        for c in lab.criteria:
            assert c.metric in m, (lab.id, c.id, c.metric)
        if lab.objective is not None:
            assert lab.objective.metric in m


# --- the reader's-partition trace --------------------------------------------


def test_the_default_scenario_is_the_happy_paths_partition():
    """``Scenario()`` is the trace's own partition and running demand: the
    serving step agrees with the happy path's running step."""
    happy = next(s for s in simulate() if s.phase == "running")
    run = simulate_scenario(Scenario())[-1]
    for field in (
        "demand_units", "delivered_units", "delivered_total",
        "cf_delivered_units", "memory_slices_allocated", "sm_slices_allocated",
        "instance_memory_gb", "gpu_watts", "neighbours_disturbed",
        "idle_capacity_stranded_percent", "active_regions",
    ):
        assert getattr(run, field) == getattr(happy, field), field
    assert scenario_anatomy(Scenario()) == ANATOMY


def test_scenario_traces_hold_the_trace_invariants():
    assert_trace_invariants(simulate_scenario(Scenario()), PROFILE)
    assert_deterministic(lambda: simulate_scenario(Scenario()))
    regions = {r.id for r in ANATOMY.regions}
    for sc in GRID:
        trace = simulate_scenario(sc)
        assert [s.step for s in trace] == list(range(len(trace)))
        clock = [s.elapsed_seconds for s in trace]
        assert clock == sorted(set(clock)), sc
        order = [RUN_PHASES.index(s.phase) for s in trace]
        assert order == sorted(order), sc
        assert all(set(s.active_regions) <= regions for s in trace)


def test_placement_never_overlaps_and_never_breaks_the_ledger():
    for combo in itertools.product(NAMES, repeat=4):
        starts, errors = place(list(combo))
        taken: list[int] = []
        sm = 0
        for name, start in zip(combo, starts):
            if start < 0:
                continue
            assert start in PLACEMENTS[name]
            span = list(range(start, start + PROFILES[name]["mem"]))
            assert not set(span) & set(taken) and span[-1] < MEMORY_SLICES
            taken += span
            sm += PROFILES[name]["sm"]
        assert sm <= SM_SLICES
        assert errors == sum(1 for n, s in zip(combo, starts) if n and s < 0)


def test_the_ledger_and_the_walls_hold_on_every_step_of_every_scenario():
    for sc in GRID:
        for s in simulate_scenario(sc):
            assert s.sm_slices_allocated + s.sm_slices_free == SM_SLICES
            assert s.memory_slices_allocated + s.memory_slices_free == MEMORY_SLICES
            assert s.delivered_total == sum(s.delivered_units) <= GPU_UNITS
            assert s.unmet_units == sum(s.demand_units) - s.delivered_total
            for i in range(4):
                assert s.delivered_units[i] <= min(s.demand_units[i], s.instance_units[i])
                if s.out_of_memory[i] or not s.instance_profiles[i]:
                    assert s.delivered_units[i] == 0
            # MIG's hero counter holds for any partition.
            assert s.neighbours_disturbed == 0


def test_a_fault_stops_one_tenant_under_mig_and_all_under_time_slicing():
    trace = simulate_scenario(REFERENCE_SOLUTIONS["a-bigger-slice-for-the-busy-tenant"])
    running = next(s for s in trace if s.phase == "running")
    fault = next(s for s in trace if s.phase == "fault")
    actor = fault.actor - 1
    assert running.demand_units[actor] == max(running.demand_units)
    assert fault.delivered_units[actor] == 0
    others = [i for i in range(4) if i != actor]
    assert [fault.delivered_units[i] for i in others] == [running.delivered_units[i] for i in others]
    assert fault.cf_delivered_total == 0 and fault.cf_neighbours_disturbed == 3


def test_scenario_prose_carries_no_number():
    """Prose is keyed to the phase, so the same words must be true whatever
    was configured."""
    a = simulate_scenario(Scenario())
    b = simulate_scenario(REFERENCE_SOLUTIONS["stranded-by-memory"])
    by_phase = {s.phase: (s.label, s.description) for s in a}
    for s in b:
        assert (s.label, s.description) == by_phase[s.phase]
    descriptions = {s.description for s in a}
    for variants in registry().values():
        if variants[3] in descriptions:
            for text in variants.values():
                assert not any(ch.isdigit() for ch in text), text


def test_an_idle_scenario_has_no_fault_to_show():
    trace = simulate_scenario(Scenario(demand_units=[0, 0, 0, 0]))
    assert [s.phase for s in trace] == ["whole", "enable", "partition", "running", "steady"]
    assert trace[-1].delivered_total == 0 and trace[-1].actor == 0


def test_the_run_map_is_the_map_relabelled():
    sc = REFERENCE_SOLUTIONS["stranded-by-memory"]
    run_map = scenario_anatomy(sc)
    assert [r.id for r in run_map.regions] == [r.id for r in ANATOMY.regions]
    assert [(r.x, r.y, r.h) for r in run_map.regions] == [(r.x, r.y, r.h) for r in ANATOMY.regions]
    lanes = [r for r in run_map.regions if r.id.startswith("sm-i")]
    assert sum(r.sm_slices for r in lanes) == 7
    assert sum(r.memory_slices for r in run_map.regions) == 8
    for r in run_map.regions:
        assert r.x + r.w <= run_map.width
    empty = scenario_anatomy(Scenario(profiles=["7g.80gb", "", "", "1g.10gb"]))
    assert [r.label for r in empty.regions if r.id.endswith("-i2")] == ["No instance"] * 4


# --- work -----------------------------------------------------------------------


def test_work_is_zero_at_idle_and_scales_with_what_is_delivered():
    assert _metrics(Scenario(demand_units=[0, 0, 0, 0]))["deliveredUnits"] == 0
    half = _metrics(Scenario(demand_units=[60, 60, 60, 10]))
    full = _metrics(Scenario())
    assert 0 < half["deliveredUnits"] < full["deliveredUnits"]


def test_a_tenant_that_cannot_start_delivers_nothing():
    m = _metrics(Scenario.model_validate(LABS[0].start))
    assert m["tenantsOutOfMemory"] == 4 and m["deliveredUnits"] == 0
    assert m["instancesCreated"] == 4


# --- each lab's lesson stays true in the engine ------------------------------


def test_lab_one_is_decided_by_memory_and_ranked_by_idle_compute():
    lab = "memory-decides-the-profile"
    start = Scenario.model_validate(LABS[0].start)
    assert _failed(lab, start) == ["work", "memory-fits"]
    assert PROFILES["1g.10gb"]["gb"] < 18 <= PROFILES["1g.20gb"]["gb"]
    wide = grade_scenario(lab, start.model_copy(update={
        "profiles": ["2g.20gb", "2g.20gb", "2g.20gb", "1g.20gb"],
    }))
    ref = grade_scenario(lab, REFERENCE_SOLUTIONS[lab])
    assert wide.passed and wide.score == PASS_FLOOR and ref.score == 100


def test_lab_two_needs_the_larger_profile_and_a_legal_order():
    lab = "a-bigger-slice-for-the-busy-tenant"
    start = Scenario.model_validate(LABS[1].start)
    assert _failed(lab, start) == ["work", "nothing-unmet"]
    assert _metrics(start)["strandedPercent"] > 0
    wrong_order = GAMING_ATTEMPTS[lab]["the right profiles in the wrong order"]
    assert sorted(wrong_order.profiles) == sorted(REFERENCE_SOLUTIONS[lab].profiles)
    assert "placement-valid" in _failed(lab, wrong_order)
    assert grade_scenario(lab, REFERENCE_SOLUTIONS[lab]).score == 100


def test_lab_three_strands_compute_whatever_the_partition():
    lab = "stranded-by-memory"
    best = 0.0
    demand, memory = [260, 150, 120, 40], [18, 8, 8, 35]
    for combo in itertools.product(NAMES[1:], repeat=4):
        if place(list(combo))[1]:
            continue  # an instance that cannot be created fails the lab
        for order in itertools.permutations(range(4)):
            sc = Scenario(
                profiles=list(combo),
                demand_units=[demand[i] for i in order],
                memory_gb=[memory[i] for i in order],
            )
            r = grade_scenario(lab, sc)
            if r.passed:
                best = max(best, r.metrics["deliveredUnits"])
                assert r.metrics["strandedPercent"] > 0
    ref = grade_scenario(lab, REFERENCE_SOLUTIONS[lab])
    assert best == ref.metrics["deliveredUnits"] == LABS[2].objective.par
    assert ref.score == 100


# --- the wire ------------------------------------------------------------------


def test_grading_a_lab_needs_only_data():
    for lab in LABS:
        again = Lab.model_validate_json(lab.model_dump_json(by_alias=True))
        m = _metrics(REFERENCE_SOLUTIONS[lab.id])
        assert grade(again, m).model_dump() == grade(lab, m).model_dump()


def test_the_api_lists_labs_and_grades_them():
    listed = CLIENT.get("/api/labs").json()
    assert [l["id"] for l in listed] == [lab.id for lab in LABS]
    for lab in listed:
        start = CLIENT.post(f"/api/labs/{lab['id']}/grade", json=lab["start"]).json()
        assert start["passed"] is False and start["score"] < PASS_FLOOR
    assert CLIENT.post("/api/labs/nope/grade", json={}).status_code == 404
    assert CLIENT.post(
        "/api/labs/stranded-by-memory/grade", json={"profiles": ["9g.90gb", "", "", ""]}
    ).status_code == 422


def test_no_solution_is_served():
    listed = CLIENT.get("/api/labs").json()
    assert "reference" not in CLIENT.get("/api/labs").text.lower()
    for lab in LABS:
        ref = REFERENCE_SOLUTIONS[lab.id].model_dump(by_alias=True)
        assert all(l["start"] != ref for l in listed)


def test_lab_prose_changes_with_the_level_and_numbers_do_not():
    by_level = {lv: CLIENT.get(f"/api/labs?level={lv}").json() for lv in (1, 3, 5)}
    for i, lab in enumerate(LABS):
        texts = {by_level[lv][i]["goal"]["statement"] for lv in (1, 3, 5)}
        assert len(texts) == 3, lab.id
        for lv in (1, 5):
            for a, b in zip(by_level[3][i]["criteria"], by_level[lv][i]["criteria"]):
                assert (a["threshold"], a["op"], a["metric"]) == (b["threshold"], b["op"], b["metric"])


def test_post_slice_runs_the_readers_partition():
    body = CLIENT.post("/api/slice", json=LABS[2].start).json()
    assert body["inputs"] == LABS[2].start
    assert body["summary"]["tenantsOutOfMemory"] == 1
    assert body["trace"][-1]["outOfMemory"] == [True, False, False, False]
    assert_viz(body)
    plain = CLIENT.post("/api/slice", json={}).json()
    assert plain["trace"][-1]["deliveredTotal"] == 440
    assert plain["anatomy"]["regions"] == CLIENT.get("/api/anatomy").json()["regions"]
    novice = CLIENT.post("/api/slice?level=1", json={}).json()
    assert novice["trace"][0]["description"] != plain["trace"][0]["description"]
    assert CLIENT.post("/api/slice", json={"demandUnits": [1, 2]}).status_code == 422


def test_explain_entries_are_served_at_every_level():
    ids = [e.id for e in EXPLAINS]
    for lv in (1, 3, 5):
        assert [e["id"] for e in CLIENT.get(f"/api/explain?level={lv}").json()] == ids
