"""Full-trace invariants for the Dynamo-Triton batching engine, plus the
scheduler's ledger pinned directly (house style: assert over the whole
simulate() trace, no HTTP layer)."""

from __future__ import annotations

from app.anatomy import ANATOMY
from app.engine import (
    BURST_IDS,
    EXEC_BASE_US,
    EXEC_PER_ITEM_US,
    LONE_IDS,
    MAX_BATCH_SIZE,
    MAX_QUEUE_DELAY_US,
    STREAM_IDS,
    TOTAL_REQUESTS,
    arrivals,
    arrived_by,
    batch_records,
    ceiling_per_s,
    comparison,
    dynamic_run,
    end_us,
    exec_us,
    executing_at,
    gpu_busy_us_by,
    held_past_delay,
    max_hold_us_by,
    max_latency_us_by,
    no_delay_run,
    queued_at,
    run_schedule,
    served_by,
    simulate,
    single_run,
    stream_throughput_per_s,
    unaccounted_at,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "idle", "load", "lone", "stream", "backlog", "burst", "drain", "done",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
TRACE = simulate()
DYN = dynamic_run()
ONE = single_run()
NODELAY = no_delay_run()
TOP_LANE = {"queue", "batcher", "instance"}
BOTTOM_LANE = {"single-queue", "single-instance"}


def _phase(name: str):
    return [s for s in TRACE if s.phase == name]


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=["random"])


def test_the_clock_is_whole_microseconds_and_advances():
    times = [s.elapsed_us for s in TRACE]
    assert times == sorted(set(times))
    for s in TRACE:
        assert s.elapsed_ms * 1000 == s.elapsed_us


# --- the arrival sequence ----------------------------------------------------


def test_arrivals_are_fixed_arithmetic():
    a = arrivals()
    assert len(a) == TOTAL_REQUESTS == 68
    assert a == sorted(a)
    assert [a[i] for i in LONE_IDS] == [10_000, 30_000, 50_000, 70_000]
    stream = [a[i] for i in STREAM_IDS]
    assert stream == list(range(100_000, 148_000, 1_000))
    assert {a[i] for i in BURST_IDS} == {300_000} and len(BURST_IDS) == 16
    assert arrivals() == a


def test_the_cost_model_is_a_fixed_part_plus_a_part_per_request():
    assert exec_us(1) == 2_500 and exec_us(3) == 3_500 and exec_us(8) == 6_000
    for b in range(1, MAX_BATCH_SIZE + 1):
        assert exec_us(b) == EXEC_BASE_US + EXEC_PER_ITEM_US * b
        # A batch is always cheaper than its requests run separately...
        if b > 1:
            assert exec_us(b) < b * exec_us(1)
        # ...and never free: a larger batch takes longer than a smaller one.
            assert exec_us(b) > exec_us(b - 1)
    assert ceiling_per_s(1) == 400.0
    assert ceiling_per_s(4) == 1000.0
    assert ceiling_per_s(8) == 1333.3


# --- the scheduler's records -------------------------------------------------


def test_every_request_arrives_once_and_is_answered_once():
    for s in (DYN, ONE, NODELAY):
        assert [r.id for r in s.requests] == list(range(TOTAL_REQUESTS))
        in_batches = [rid for b in s.batches for rid in b.request_ids]
        assert sorted(in_batches) == list(range(TOTAL_REQUESTS))
        assert len(in_batches) == len(set(in_batches))
        for r in s.requests:
            assert not r.dropped
            assert r.arrival_us <= r.dispatch_us < r.complete_us


def test_latency_is_queue_wait_plus_batch_execution():
    """Per request, with no tolerance."""
    for s in (DYN, ONE, NODELAY):
        for r in s.requests:
            assert r.latency_us == r.queue_wait_us + exec_us(r.batch_size), r.id
            assert r.batch_size == s.batches[r.batch_id].size


def test_one_instance_runs_one_batch_at_a_time_in_arrival_order():
    for s in (DYN, ONE, NODELAY):
        for a, b in zip(s.batches, s.batches[1:]):
            assert a.complete_us <= b.dispatch_us, "two batches overlap"
            assert max(a.request_ids) < min(b.request_ids), "not first come first served"
        for b in s.batches:
            assert 1 <= b.size <= s.max_batch
            assert b.complete_us - b.dispatch_us == exec_us(b.size)


def test_batching_off_means_every_execution_is_one_request():
    assert len(ONE.batches) == TOTAL_REQUESTS
    assert all(b.size == 1 for b in ONE.batches)


def test_every_dispatch_has_one_of_three_documented_reasons():
    """A batch leaves because it is full, because the oldest request's delay
    ran out, or because the instance came free with the delay already spent.
    Nothing leaves early and nothing is held without a reason."""
    reasons = [b.reason for b in batch_records(DYN)]
    assert set(reasons) == {"full", "delay", "instance-free"}
    prev_done = 0
    for b in DYN.batches:
        oldest = DYN.requests[b.request_ids[0]]
        waited = b.dispatch_us - oldest.arrival_us
        if b.size == MAX_BATCH_SIZE:
            pass
        elif b.dispatch_us == prev_done and waited >= MAX_QUEUE_DELAY_US:
            pass
        else:
            assert waited == MAX_QUEUE_DELAY_US, b.id
        prev_done = b.complete_us


def test_the_stream_settles_at_batches_of_four():
    sizes = [b.size for b in DYN.batches]
    assert sizes == [1, 1, 1, 1, 3, 3, *[4] * 10, 2, 8, 8]
    assert len(DYN.batches) == 19


# --- the hero counters: computed, and able to count --------------------------


def test_nothing_is_dropped_on_any_step():
    """arrived = served + executing + queued on every step, in both
    configurations, each term counted separately from the records."""
    for s in TRACE:
        assert s.arrived == s.served + s.executing + s.queued
        assert s.requests_dropped == 0
        assert s.arrived == s.single_served + s.single_executing + s.single_queued
        assert s.single_requests_dropped == 0
        t = s.elapsed_us
        assert s.arrived == arrived_by(DYN, t) == arrived_by(ONE, t)
        assert s.served == served_by(DYN, t)
        assert s.executing == executing_at(DYN, t)
        assert s.queued == queued_at(DYN, t)
        assert s.single_served == served_by(ONE, t)
    assert TRACE[-1].arrived == TRACE[-1].served == TRACE[-1].single_served == 68


def test_the_dropped_counter_can_count():
    """The other half: give the same scheduler a queue limit and the same
    arrivals, and requests are rejected. Zero is a result, not a constant."""
    limited = run_schedule(arrivals(), 1, 0, max_queue_size=4)
    end = end_us(limited)
    assert unaccounted_at(limited, end) > 0
    assert unaccounted_at(limited, end) == sum(r.dropped for r in limited.requests)
    assert served_by(limited, end) + unaccounted_at(limited, end) == TOTAL_REQUESTS
    # The same limit does not trouble the batched copy until the burst.
    batched = run_schedule(arrivals(), MAX_BATCH_SIZE, MAX_QUEUE_DELAY_US, max_queue_size=4)
    stream_drops = sum(batched.requests[i].dropped for i in STREAM_IDS)
    assert stream_drops == 0


def test_the_batcher_never_holds_a_request_past_the_delay():
    for s in TRACE:
        assert s.max_queue_delay_exceeded == 0
        assert s.max_batcher_hold_us <= MAX_QUEUE_DELAY_US
    for r in DYN.requests:
        assert 0 <= r.hold_us <= MAX_QUEUE_DELAY_US
        assert r.hold_us <= r.queue_wait_us
    assert held_past_delay(DYN, MAX_QUEUE_DELAY_US) == 0
    # The bound is reached, not merely respected: lone requests wait all of it.
    assert max_hold_us_by(DYN, end_us(DYN)) == MAX_QUEUE_DELAY_US


def test_the_held_counter_can_count():
    """Measured against a stricter limit than the batcher was given, the
    same records do exceed it; and a batcher given no delay holds nothing."""
    assert held_past_delay(DYN, MAX_QUEUE_DELAY_US - 1) == len(LONE_IDS) + 1
    assert held_past_delay(DYN, 999) == len(LONE_IDS) + 2
    assert max_hold_us_by(NODELAY, end_us(NODELAY)) == 0
    assert max_hold_us_by(ONE, end_us(ONE)) == 0


def test_queue_wait_can_exceed_the_delay_and_the_hold_cannot():
    """What the delay does not bound: a request waiting for a busy instance.
    The second half of the burst waits 6 ms under a 2 ms delay."""
    second = [DYN.requests[i] for i in list(BURST_IDS)[8:]]
    assert all(r.queue_wait_us == 6_000 for r in second)
    assert all(r.hold_us == 0 for r in second)
    first = [DYN.requests[i] for i in list(BURST_IDS)[:8]]
    assert all(r.queue_wait_us == 0 and r.batch_size == 8 for r in first)
    assert TRACE[-1].max_queue_wait_us == 6_000 > MAX_QUEUE_DELAY_US


# --- the trade ---------------------------------------------------------------


def test_the_lone_request_is_slower_batched_by_exactly_the_delay():
    """The honest cost."""
    for i in LONE_IDS:
        assert ONE.requests[i].latency_us == 2_500
        assert DYN.requests[i].latency_us == 2_500 + MAX_QUEUE_DELAY_US == 4_500
        assert DYN.requests[i].batch_size == 1
        assert NODELAY.requests[i].latency_us == 2_500
    lone_end = [s for s in _phase("lone")][-1]
    assert lone_end.gpu_busy_us == lone_end.single_gpu_busy_us == 10_000


def test_three_requests_in_one_delay_window_ride_together():
    first = [DYN.requests[i] for i in list(STREAM_IDS)[:3]]
    assert {r.batch_id for r in first} == {first[0].batch_id}
    assert [r.hold_us for r in first] == [2_000, 1_000, 0]
    assert first[0].batch_size == 3
    assert exec_us(3) == 3_500 < 3 * exec_us(1) == 7_500
    # All three are answered before the third would be in the unbatched copy.
    assert first[0].complete_us < ONE.requests[first[2].id].complete_us


def test_batching_keeps_up_where_one_at_a_time_cannot():
    assert stream_throughput_per_s(ONE) == 400.0 == ceiling_per_s(1)
    assert stream_throughput_per_s(DYN) == 923.1
    end = 10**9
    assert max_latency_us_by(DYN, end, STREAM_IDS) == 7_000
    assert max_latency_us_by(ONE, end, STREAM_IDS) == 73_000
    assert max_latency_us_by(DYN, end, BURST_IDS) == 12_000
    assert max_latency_us_by(ONE, end, BURST_IDS) == 40_000
    assert gpu_busy_us_by(DYN, end) == 72_000
    assert gpu_busy_us_by(ONE, end) == 170_000 == TOTAL_REQUESTS * exec_us(1)
    assert gpu_busy_us_by(NODELAY, end) == 74_000


def test_gpu_busy_time_is_the_sum_of_the_executions():
    for s in (DYN, ONE, NODELAY):
        assert gpu_busy_us_by(s, end_us(s)) == sum(exec_us(b.size) for b in s.batches)
    for a, b in zip(TRACE, TRACE[1:]):
        assert a.gpu_busy_us <= b.gpu_busy_us <= b.elapsed_us
        assert a.single_gpu_busy_us <= b.single_gpu_busy_us <= b.elapsed_us


def test_the_comparison_rows_are_the_three_runs():
    rows = {r.id: r for r in comparison()}
    assert list(rows) == ["single", "no-delay", "dynamic"]
    assert [r.served for r in rows.values()] == [68, 68, 68]
    assert [r.dropped for r in rows.values()] == [0, 0, 0]
    assert [r.executions for r in rows.values()] == [68, 20, 19]
    assert [r.gpu_busy_us for r in rows.values()] == [170_000, 74_000, 72_000]
    assert [r.lone_latency_us for r in rows.values()] == [2_500, 2_500, 4_500]
    assert [r.stream_max_latency_us for r in rows.values()] == [73_000, 7_000, 7_000]
    assert [r.stream_throughput_per_s for r in rows.values()] == [400.0, 923.1, 923.1]


# --- the trace's shape -------------------------------------------------------


def test_counters_only_move_forward():
    for a, b in zip(TRACE, TRACE[1:]):
        for field in (
            "arrived", "served", "batches_run", "max_latency_us",
            "max_queue_wait_us", "max_batcher_hold_us", "single_served",
            "single_max_latency_us",
        ):
            assert getattr(a, field) <= getattr(b, field), (b.step, field)


def test_the_hold_is_the_unique_longest_stage():
    """The honest cost gets the dwell: a lone request queued, the batcher
    waiting, the instance idle."""
    costs = [s.cycle_cost for s in TRACE]
    longest = max(range(len(TRACE)), key=lambda i: costs[i])
    assert costs.count(max(costs)) == 1
    held = TRACE[longest]
    assert held.phase == "lone"
    assert (held.queued, held.executing, held.batch_on_gpu) == (1, 0, 0)
    assert held.single_executing == 1
    assert {"queue", "batcher"} <= set(held.active_regions)
    assert "instance" not in held.active_regions


def test_nothing_arrives_before_the_model_is_loaded():
    for s in _phase("idle") + _phase("load"):
        assert s.arrived == 0 and s.batches_run == 0
        assert not set(s.active_regions) & {"clients", "frontend", "queue", "batcher"}


def test_a_lane_is_lit_only_when_it_has_done_work():
    """The map does not light a queue that stayed empty or an instance that
    stayed idle: a lit block has work now, or finished some since the
    previous step (the load step, which creates the instances, aside)."""
    for prev, s in zip(TRACE, TRACE[1:]):
        lit = set(s.active_regions)
        if s.phase == "load":
            continue
        top_worked = s.executing > 0 or s.served > prev.served
        bottom_worked = s.single_executing == 1 or s.single_served > prev.single_served
        if "instance" in lit:
            assert top_worked, s.step
        if "queue" in lit:
            assert s.queued > 0 or top_worked, s.step
        if "single-instance" in lit:
            assert bottom_worked, s.step
        if "single-queue" in lit:
            assert s.single_queued > 0 or prev.single_queued > 0, s.step


def test_the_signature_step_shows_the_first_shared_batch():
    s = next(x for x in TRACE if x.label.startswith("Three requests inside one delay window"))
    assert s.phase == "stream"
    assert (s.batch_on_gpu, s.executing, s.queued) == (3, 3, 0)
    assert (s.single_executing, s.single_queued) == (1, 2)
    assert TOP_LANE <= set(s.active_regions)


def test_the_batched_copy_finishes_first_and_the_unbatched_one_drains_later():
    drain = _phase("drain")[0]
    assert drain.served == 68 and drain.single_served < 68
    assert drain.single_queued == 11
    backlog = _phase("backlog")[0]
    assert backlog.single_queued == 0 and backlog.single_max_latency_us == 73_000
    stream_end = _phase("stream")[-1]
    assert stream_end.served == 52 and stream_end.single_queued == 27
    assert not TOP_LANE & set(backlog.active_regions)
    assert BOTTOM_LANE <= set(backlog.active_regions)


def test_the_final_ledger():
    last = TRACE[-1]
    assert last.phase == "done"
    assert (last.arrived, last.served, last.queued, last.executing) == (68, 68, 0, 0)
    assert (last.single_served, last.single_queued, last.single_executing) == (68, 0, 0)
    assert (last.batches_run, last.gpu_busy_us, last.single_gpu_busy_us) == (19, 72_000, 170_000)
    assert (last.max_latency_us, last.single_max_latency_us) == (12_000, 73_000)
    assert last.requests_dropped == 0 and last.max_queue_delay_exceeded == 0
