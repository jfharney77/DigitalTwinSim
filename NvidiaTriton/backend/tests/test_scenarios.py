"""The ``queue-overflows`` scenario: arrivals exceed a bounded queue.

House style: assert over the whole trace. The shared trace invariants come
from twinkit.testing; what stays here is what must hold because the queue
overflowed, and that adding the scenario left the happy path exactly as it
was."""

from __future__ import annotations

import hashlib
import json

from fastapi.testclient import TestClient

import app.overflow as overflow_module
from app.anatomy import ANATOMY
from app.engine import (
    MAX_BATCH_SIZE,
    MAX_QUEUE_DELAY_US,
    end_us,
    exec_us,
    held_past_delay,
    max_queue_wait_us_by,
    served_by,
)
from app.leveling import variant_for
from app.main import app as api
from app.overflow import (
    DEFAULT,
    PHASE_ORDER,
    QUEUE_LIMIT,
    SCENARIO,
    SCENARIO_ID,
    SURGE_COUNT,
    arrivals,
    dynamic_run,
    rejected_by,
    simulate_overflow,
    single_run,
    worst_admitted_wait_us,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
CLIENT = TestClient(api)

# sha256 of the happy-path trace as served, per reading level, taken before
# the scenario was added (2026-12-04).
HAPPY_SHA256 = {
    1: "cf8759bbf4512916f5ac966b78e36c0e88a7b0e75b52c6577056fe599659b4d8",
    3: "f0513dd37b08dbc5363d8c1c34dd0e47d7fc9f56206b4649bb02e98efa753d9c",
    5: "41b915d7de907649cdeca852ac8f77dfd0ed53ed323bd71291d647c0bf59cfda",
}


def _digest(trace: list[dict]) -> str:
    blob = json.dumps(trace, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def _at(phase: str):
    return next(s for s in simulate_overflow() if s.phase == phase)


# --- the happy path is untouched ---------------------------------------------


def test_the_happy_path_is_byte_identical():
    for level, want in HAPPY_SHA256.items():
        body = CLIENT.get(f"/api/batch?level={level}").json()
        assert _digest(body["trace"]) == want, f"level {level}"
        assert "scenario" not in body
    named = CLIENT.get(f"/api/batch?scenario={DEFAULT.id}").json()
    assert _digest(named["trace"]) == HAPPY_SHA256[3]


# --- shared invariants -------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_overflow(), PROFILE)
    assert_deterministic(simulate_overflow)


def test_the_scenario_module_is_pure():
    assert_engine_is_pure(overflow_module)


# --- what fails ----------------------------------------------------------------


def test_the_surge_is_more_than_the_model_can_serve():
    """The overflow is forced by arithmetic: 2,000 a second arrive and a
    full batch of 8 serves 1,333 a second."""
    times = arrivals()
    assert len(times) == SURGE_COUNT == 96
    spacing = {b - a for a, b in zip(times, times[1:])}
    assert spacing == {500}
    arrival_rate = 1_000_000 / 500
    ceiling = MAX_BATCH_SIZE * 1_000_000 / exec_us(MAX_BATCH_SIZE)
    assert arrival_rate == 2000 and round(ceiling, 1) == 1333.3
    assert arrival_rate > ceiling


def test_requests_are_rejected_and_the_hero_counter_counts_them():
    trace = simulate_overflow()
    assert trace[0].requests_dropped == 0
    assert trace[-1].requests_dropped == 19
    assert trace[-1].single_requests_dropped == 61
    dropped = [s.requests_dropped for s in trace]
    assert dropped == sorted(dropped), "a rejection was taken back"
    assert _at("filling").requests_dropped == 0
    assert _at("overflow").requests_dropped == 1


def test_the_rejections_are_the_queue_limits_doing():
    """Triton's default queue (no maximum) rejects nothing on the same
    surge, and its last request waits past the bound the limit gives."""
    unbounded = dynamic_run(queue_limit=0)
    assert not any(r.dropped for r in unbounded.requests)
    assert max_queue_wait_us_by(unbounded, end_us(unbounded)) > worst_admitted_wait_us()
    assert sum(r.dropped for r in dynamic_run().requests) == 19


def test_a_request_is_rejected_only_when_the_queue_is_full():
    for run in (dynamic_run(), single_run()):
        for r in run.requests:
            if not r.dropped:
                continue
            waiting = [
                a for a in run.requests
                if not a.dropped and a.id < r.id and a.dispatch_us >= r.arrival_us
            ]
            assert len(waiting) == QUEUE_LIMIT, f"request {r.id}"


# --- what must still hold --------------------------------------------------------


def test_the_ledger_closes_on_every_step_with_the_rejections_as_a_row():
    for s in simulate_overflow():
        assert s.arrived == s.served + s.executing + s.queued + s.requests_dropped, s.step
        assert s.arrived == (
            s.single_served + s.single_executing + s.single_queued
            + s.single_requests_dropped
        ), s.step
        assert s.queued <= QUEUE_LIMIT and s.single_queued <= QUEUE_LIMIT


def test_rejections_are_counted_two_ways_that_agree():
    """The trace reads the remainder of the ledger; the scheduler also marks
    each rejected request. They must be the same number at every instant."""
    dyn, one = dynamic_run(), single_run()
    for s in simulate_overflow():
        assert s.requests_dropped == rejected_by(dyn, s.elapsed_us), s.step
        assert s.single_requests_dropped == rejected_by(one, s.elapsed_us), s.step


def test_no_admitted_request_is_held_past_the_delay():
    trace = simulate_overflow()
    assert all(s.max_queue_delay_exceeded == 0 for s in trace)
    assert all(s.max_batcher_hold_us <= MAX_QUEUE_DELAY_US for s in trace)
    dyn = dynamic_run()
    assert held_past_delay(dyn, MAX_QUEUE_DELAY_US) == 0
    # The same reader does count when the batcher really over-holds.
    assert held_past_delay(dyn, MAX_QUEUE_DELAY_US - 1) > 0


def test_the_limit_bounds_the_wait_of_every_admitted_request():
    dyn = dynamic_run()
    bound = worst_admitted_wait_us()
    assert bound == 12_000
    waits = [r.queue_wait_us for r in dyn.requests if not r.dropped]
    assert max(waits) == 11_500 <= bound
    assert simulate_overflow()[-1].max_queue_wait_us == 11_500


def test_every_admitted_request_is_served():
    for run, served in ((dynamic_run(), 77), (single_run(), 35)):
        admitted = [r for r in run.requests if not r.dropped]
        assert all(r.complete_us > 0 for r in admitted)
        assert served_by(run, end_us(run)) == len(admitted) == served
    last = simulate_overflow()[-1]
    assert (last.served, last.single_served) == (77, 35)
    assert last.executing == last.queued == 0


def test_batching_rejects_fewer_behind_the_same_limit():
    for s in simulate_overflow():
        assert s.requests_dropped <= s.single_requests_dropped, s.step


def test_the_numbers_the_prose_quotes():
    f, o, sh, d, c = (_at(p) for p in ("filling", "overflow", "shedding", "drain", "closed"))
    assert (f.arrived, f.served, f.executing, f.queued, f.single_requests_dropped) == (29, 13, 8, 8, 7)
    assert (o.arrived, o.served, o.executing, o.queued, o.single_requests_dropped) == (38, 21, 8, 8, 14)
    assert (sh.arrived, sh.served, sh.queued, sh.requests_dropped, sh.single_requests_dropped) == (71, 37, 16, 10, 41)
    assert (d.served, d.executing, d.queued, d.requests_dropped) == (61, 8, 8, 19)
    assert (c.batches_run, c.gpu_busy_us, c.max_latency_us, c.single_max_latency_us) == (10, 58_500, 17_500, 42_000)
    first_single_rejection = next(r for r in single_run().requests if r.dropped)
    assert first_single_rejection.arrival_us == 20_000


# --- the API -------------------------------------------------------------------


def test_the_endpoint_serves_the_scenario():
    body = CLIENT.get(f"/api/batch?scenario={SCENARIO_ID}").json()
    assert body["scenario"]["id"] == SCENARIO_ID
    assert [s["phase"] for s in body["trace"]] == PHASE_ORDER
    assert body["trace"][-1]["requestsDropped"] == 19
    assert body["trace"][0]["queueLimit"] == QUEUE_LIMIT
    assert "max_queue_size: 16" in body["configText"]
    assert sum(b["size"] for b in body["batches"]) == 77
    assert_viz(body)


def test_the_hero_counter_carries_the_unbatched_count_beside_its_own():
    """Drawn from the trace, not typed in: 0 beside 0 on the happy path,
    19 beside 61 when the queue overflows."""
    for query, want in (("", (0, 0)), (f"?scenario={SCENARIO_ID}", (19, 61))):
        body = CLIENT.get(f"/api/batch{query}").json()
        hero = body["viz"]["heroCounters"][0]
        assert hero["field"] == "requestsDropped"
        assert hero["counterfactualLabel"] == "batching off"
        last = body["trace"][-1]
        assert (last[hero["field"]], last[hero["counterfactualField"]]) == want


def test_the_scenarios_are_listed_and_an_unknown_one_is_a_404():
    listed = CLIENT.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == [DEFAULT.id, SCENARIO_ID]
    failure = listed[1]
    assert failure["whatFails"] and failure["whatHolds"] and failure["basis"]
    assert all(src["url"].startswith("https://") for src in failure["sources"])
    assert CLIENT.get("/api/batch?scenario=no-such-thing").status_code == 404


def test_every_cited_url_is_one_the_twin_already_cites():
    known = {s.url for s in ANATOMY.sources}
    assert {s.url for s in SCENARIO.sources} <= known


def test_the_new_prose_is_leveled():
    for s in simulate_overflow():
        novice = variant_for(s.description, 1)
        expert = variant_for(s.description, 5)
        assert novice != s.description != expert, s.step
        assert len(novice) > len(s.description) > len(expert), s.step
    one = CLIENT.get(f"/api/batch?scenario={SCENARIO_ID}&level=1").json()
    five = CLIENT.get(f"/api/batch?scenario={SCENARIO_ID}&level=5").json()
    assert one["trace"][3]["description"] != five["trace"][3]["description"]
    # Numbers do not move with the reading level.
    strip = lambda body: [{k: v for k, v in s.items() if k != "description"} for s in body["trace"]]
    assert strip(one) == strip(five)
    assert one["scenario"]["summary"] != five["scenario"]["summary"]
