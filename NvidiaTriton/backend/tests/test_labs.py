"""Graded labs (docs/LAB_PATTERN.md, future_enhancements/27): the shared
invariants, the reader's-scenario trace behind ``POST /api/batch``, and the
scheduling facts each lab's lesson depends on staying true."""

from __future__ import annotations

import itertools

from fastapi.testclient import TestClient

import app.labs as labs_module
import app.presets as presets_module
from app.anatomy import ANATOMY
from app.engine import (
    EXEC_BASE_US,
    EXEC_PER_ITEM_US,
    MAX_QUEUE_DELAY_US,
    ceiling_per_s,
    comparison,
    exec_us,
    scenario_arrivals,
    scenario_comparison,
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
PHASE_ORDER = [
    "idle", "load", "lone", "stream", "backlog", "burst", "drain", "done",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

GRID = [
    Scenario(
        max_batch_size=b, max_queue_delay_us=d, max_queue_size=q,
        stream_requests=n, stream_spacing_us=gap,
    )
    for b, d, q, (n, gap) in itertools.product(
        (1, 4, 8, 32), (0, 2_000, 9_000), (0, 4, 24), ((48, 1_000), (96, 500)),
    )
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
        assert lab.objective.equation == by_id[lab.objective.explain_id]


def test_the_explain_equations_quote_the_engines_own_arithmetic():
    by_id = {e.id: e.equation for e in EXPLAINS}
    assert f"{EXEC_BASE_US // 1000} ms + {EXEC_PER_ITEM_US / 1000} ms" in by_id["execution-cost"]
    for b, shown in ((1, "400/s"), (8, "1,333/s"), (16, "1,600/s")):
        assert f"{b}: {shown}" in by_id["ceiling"]
        assert f"{int(ceiling_per_s(b)):,}/s" == shown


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
        assert lab.objective.metric in m


# --- the reader's-scenario trace ---------------------------------------------


def test_the_default_scenario_is_the_happy_paths_configuration():
    """``Scenario()`` runs the same scheduler on the same arrivals as
    ``simulate()``: the closing counts and the comparison rows agree."""
    sc = Scenario()
    happy, run = simulate()[-1], simulate_scenario(sc)[-1]
    for field in (
        "arrived", "served", "batches_run", "gpu_busy_us", "max_latency_us",
        "max_batcher_hold_us", "single_served", "single_gpu_busy_us",
        "single_max_latency_us",
    ):
        assert getattr(run, field) == getattr(happy, field), field
    theirs = {r.id: r for r in comparison()}
    for row in scenario_comparison(sc):
        want = theirs[row.id]
        assert (row.executions, row.gpu_busy_us, row.lone_latency_us) == (
            want.executions, want.gpu_busy_us, want.lone_latency_us,
        ), row.id


def test_scenario_traces_hold_the_trace_invariants():
    assert_trace_invariants(simulate_scenario(Scenario()), PROFILE)
    assert_deterministic(lambda: simulate_scenario(Scenario()))
    for sc in GRID:
        trace = simulate_scenario(sc)
        assert [s.step for s in trace] == list(range(len(trace)))
        clock = [s.elapsed_us for s in trace]
        assert clock == sorted(set(clock)), sc
        order = [PHASE_ORDER.index(s.phase) for s in trace]
        assert order == sorted(order), sc
        regions = {r.id for r in ANATOMY.regions}
        assert all(set(s.active_regions) <= regions for s in trace)


def test_the_ledger_closes_on_every_step_of_every_scenario():
    for sc in GRID:
        total = len(scenario_arrivals(sc))
        for s in simulate_scenario(sc):
            assert s.arrived == s.served + s.executing + s.queued + s.requests_dropped
            assert s.arrived == (
                s.single_served + s.single_executing + s.single_queued
                + s.single_requests_dropped
            )
            # The batcher never holds past the configured delay.
            assert s.max_queue_delay_exceeded == 0
        last = simulate_scenario(sc)[-1]
        assert last.arrived == total
        assert last.executing == last.queued == 0
        assert last.single_executing == last.single_queued == 0
        if sc.max_queue_size == 0:
            assert last.requests_dropped == 0 and last.served == total


def test_scenario_prose_carries_no_number():
    """Prose is keyed to the phase: the same words must be true whatever
    was configured, so a description may not quote a count or a timing."""
    a = simulate_scenario(Scenario())
    b = simulate_scenario(Scenario(max_batch_size=32, max_queue_delay_us=9_000, max_queue_size=4))
    by_phase = {s.phase: (s.label, s.description) for s in a}
    for s in b:
        assert (s.label, s.description) == by_phase[s.phase]
    for variants in registry().values():
        if variants[3] in {s.description for s in a}:
            for text in variants.values():
                assert not any(ch.isdigit() for ch in text.replace("batch-1", "")), text


def test_an_empty_scenario_still_plays():
    trace = simulate_scenario(Scenario(lone_requests=0, stream_requests=0, burst_requests=0))
    assert [s.phase for s in trace] == ["idle", "load", "drain", "done"]
    assert trace[-1].arrived == 0


# --- work -----------------------------------------------------------------------


def test_work_is_zero_at_idle_and_scales_with_what_is_answered():
    idle = _metrics(Scenario(lone_requests=0, stream_requests=0, burst_requests=0))
    assert idle["workPerS"] == 0
    full = _metrics(Scenario())
    thinner = _metrics(Scenario(burst_requests=0))
    assert 0 < thinner["workPerS"] < full["workPerS"]


def test_rejected_requests_are_not_work():
    start = Scenario.model_validate(LABS[2].start)
    shed, unbounded = _metrics(start), _metrics(start.model_copy(update={"max_queue_size": 0}))
    assert shed["rejectedRequests"] > 0 and unbounded["rejectedRequests"] == 0
    assert shed["workPerS"] < unbounded["workPerS"]
    assert shed["unaccountedRequests"] == unbounded["unaccountedRequests"] == 0


# --- each lab's lesson stays true in the engine ------------------------------


def test_lab_one_turns_on_the_ceiling_and_the_delay():
    lab = "keep-pace-with-the-stream"
    assert ceiling_per_s(1) < ceiling_per_s(2) < 1000 <= ceiling_per_s(4)
    # Batching off fails on the stream's latency and on nothing else.
    assert _failed(lab, Scenario(max_batch_size=1, max_queue_delay_us=0)) == ["stream-latency"]
    # A batch of 4 keeps pace and passes with nothing to spare on GPU time.
    r4 = grade_scenario(lab, Scenario(max_batch_size=4, max_queue_delay_us=0))
    ref = grade_scenario(lab, REFERENCE_SOLUTIONS[lab])
    assert r4.passed and r4.score == PASS_FLOOR and ref.score == 100
    # More delay means fewer executions, until the delay itself breaks the bound.
    assert _failed(lab, Scenario(max_batch_size=16, max_queue_delay_us=4_000)) == ["stream-latency"]


def test_lab_two_turns_on_the_delay_and_the_batch_limit():
    lab = "spare-the-lone-request"
    m = _metrics(Scenario())
    assert m["loneLatencyMs"] * 1000 == MAX_QUEUE_DELAY_US + exec_us(1)
    # Delay 0 alone fixes the lone requests and leaves the burst too slow.
    assert _failed(lab, Scenario(max_batch_size=8, max_queue_delay_us=0)) == ["burst-latency"]
    # A batch that holds the burst alone leaves the lone requests taxed.
    assert _failed(lab, Scenario(max_batch_size=16, max_queue_delay_us=2_000)) == ["lone-latency"]
    half = grade_scenario(lab, Scenario(max_batch_size=16, max_queue_delay_us=500))
    assert half.passed and half.score == PASS_FLOOR


def test_lab_three_cannot_be_passed_by_the_queue_limit_alone():
    lab = "shed-the-least"
    start = Scenario.model_validate(LABS[2].start)
    for limit in range(1, 65):
        sc = start.model_copy(update={"max_queue_size": limit})
        assert not grade_scenario(lab, sc).passed, limit
    longer = start.model_copy(update={"max_queue_size": 32})
    assert _failed(lab, longer) == ["admitted-latency"]
    # The surge is above the ceiling at every batch size the model allows.
    assert all(ceiling_per_s(b) < 2000 for b in range(1, 33))
    assert grade_scenario(lab, REFERENCE_SOLUTIONS[lab]).score == 100


# --- the wire ------------------------------------------------------------------


def test_grading_a_lab_needs_only_data():
    """A Lab dumped to JSON plus a metrics dict is the whole grading spec."""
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
        "/api/labs/shed-the-least/grade", json={"maxBatchSize": 0}
    ).status_code == 422


def test_no_solution_is_served():
    blob = CLIENT.get("/api/labs").text
    assert "REFERENCE" not in blob and "reference" not in blob.lower()
    for lab in LABS:
        ref = REFERENCE_SOLUTIONS[lab.id].model_dump(by_alias=True)
        assert all(l["start"] != ref for l in CLIENT.get("/api/labs").json())


def test_lab_prose_changes_with_the_level_and_numbers_do_not():
    by_level = {lv: CLIENT.get(f"/api/labs?level={lv}").json() for lv in (1, 3, 5)}
    for i, lab in enumerate(LABS):
        texts = {by_level[lv][i]["goal"]["statement"] for lv in (1, 3, 5)}
        assert len(texts) == 3, lab.id
        for lv in (1, 5):
            for a, b in zip(by_level[3][i]["criteria"], by_level[lv][i]["criteria"]):
                assert (a["threshold"], a["op"], a["metric"]) == (b["threshold"], b["op"], b["metric"])


def test_post_batch_runs_the_readers_scenario():
    body = CLIENT.post("/api/batch", json=LABS[2].start).json()
    assert body["inputs"] == LABS[2].start
    assert body["trace"][-1]["requestsDropped"] == body["summary"]["rejected"] > 0
    assert body["trace"][-1]["queueLimit"] == LABS[2].start["maxQueueSize"]
    assert "max_queue_size: 16" in body["configText"]
    assert_viz(body)
    plain = CLIENT.post("/api/batch", json={}).json()
    assert plain["trace"][-1]["served"] == 68 and plain["trace"][-1]["queueLimit"] is None
    assert CLIENT.post("/api/batch", json={"streamSpacingUs": 1}).status_code == 422
    novice = CLIENT.post("/api/batch?level=1", json={}).json()
    assert novice["trace"][0]["description"] != plain["trace"][0]["description"]


def test_explain_entries_are_served_at_every_level():
    ids = [e.id for e in EXPLAINS]
    for lv in (1, 3, 5):
        assert [e["id"] for e in CLIENT.get(f"/api/explain?level={lv}").json()] == ids
