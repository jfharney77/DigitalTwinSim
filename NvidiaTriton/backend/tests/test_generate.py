"""In-flight batching for a model that generates (DCI-119). The test names
state the claims; the pinned figures are this module's own seeded runs."""

from __future__ import annotations

import ast
import inspect

import pytest
from fastapi.testclient import TestClient

from app import generate as gen
from app.generate import (
    INFLIGHT,
    KV_TOKENS,
    MAX_UTIL,
    NO_EVICT,
    PROMPT_TOKENS,
    V1,
    expected_occupancy,
    generate_response,
    requests,
    schedule,
    step_seconds,
)
from app.main import app
from twinkit.testing import IMPURE_MODULES

R = generate_response()
SAT = {(r.triton_max_batch_size, r.batching_strategy): r for r in R.saturated}
LOOP = {(r.triton_max_batch_size, r.load, r.batching_strategy): r for r in R.open_loop}
KV = {k.batch_scheduler_policy: k for k in R.kv}


def test_the_module_is_pure_and_its_only_randomness_is_seeded():
    tree = ast.parse(inspect.getsource(gen))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            imported.add(node.module.split(".")[0])
    assert not imported & (IMPURE_MODULES - {"random"})
    uses = {
        n.attr for n in ast.walk(tree)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "random"
    }
    assert uses == {"Random"}


def test_a_decode_step_is_mostly_the_weights():
    assert step_seconds(8 * 776) * 1000 == pytest.approx(5.02, abs=0.005)
    assert step_seconds(32 * 776) * 1000 == pytest.approx(5.75, abs=0.005)
    assert step_seconds(32 * 776) / step_seconds(8 * 776) == pytest.approx(1.145, abs=0.005)


@pytest.mark.parametrize("batch", [8, 32])
def test_run_to_completion_occupancy_matches_the_closed_form(batch):
    sim = SAT[(batch, V1)].occupancy
    assert sim == pytest.approx(expected_occupancy(batch), rel=0.02)


def test_the_closed_form():
    assert round(expected_occupancy(8), 3) == 0.578
    assert round(expected_occupancy(32), 3) == 0.531


@pytest.mark.parametrize("batch,tokens_v1,tokens_if", [(8, 944, 1601), (32, 3249, 5641)])
def test_the_saturated_table(batch, tokens_v1, tokens_if):
    v1, inf = SAT[(batch, V1)], SAT[(batch, INFLIGHT)]
    assert round(v1.tokens_per_s) == tokens_v1
    assert round(inf.tokens_per_s) == tokens_if
    assert 1.6 <= inf.tokens_per_s / v1.tokens_per_s <= 1.9


# (batch, load, strategy): mean, p99, mean of replies <= 64 tokens, seconds.
OPEN_LOOP = {
    (8, 0.5, V1): (2.27, 4.37, 1.17),
    (8, 0.5, INFLIGHT): (1.29, 2.48, 0.19),
    (8, 0.85, V1): (2.87, 5.85, 1.83),
    (8, 0.85, INFLIGHT): (1.31, 2.51, 0.20),
    (32, 0.85, V1): (2.70, 4.92, 1.52),
    (32, 0.85, INFLIGHT): (1.37, 2.64, 0.21),
}


@pytest.mark.parametrize("key", list(OPEN_LOOP))
def test_the_open_loop_table(key):
    r = LOOP[key]
    assert (round(r.mean_s, 2), round(r.p99_s, 2), round(r.mean_short_s, 2)) == OPEN_LOOP[key]


def test_a_short_reply_waits_about_eight_times_longer_held_to_the_longest():
    ratio = LOOP[(8, 0.85, V1)].mean_short_s / LOOP[(8, 0.85, INFLIGHT)].mean_short_s
    assert 7 <= ratio <= 10


def test_tokens_are_conserved_and_nothing_is_dropped():
    for r in R.saturated + R.open_loop + [k.run for k in R.kv]:
        assert r.tokens_served == r.tokens
        assert r.requests_dropped == 0


def test_in_flight_never_leaves_a_slot_empty_while_requests_wait():
    reqs = requests(400, 0, 3)
    run = schedule(reqs, 8, INFLIGHT, strip_steps=100_000)
    segs = [seg for row in run["segments"] for seg in row]
    # Requests are admitted in arrival order, so the queue is empty from the
    # step the last one starts; before it no slot is ever empty.
    last_admitted = next(start for start, _, rid in segs if rid == len(reqs) - 1)
    empty = [start for start, _, rid in segs if rid < 0]
    assert empty and min(empty) > last_admitted
    # Run to completion leaves slots empty long before its queue is empty.
    v1 = schedule(reqs, 8, V1, strip_steps=100_000)
    v1_segs = [seg for row in v1["segments"] for seg in row]
    v1_last = next(start for start, _, rid in v1_segs if rid == len(reqs) - 1)
    assert min(start for start, _, rid in v1_segs if rid < 0) < v1_last


def test_the_slot_strip_shows_empty_cells_only_when_held_to_the_longest():
    strips = {s.batching_strategy: s for s in R.strips}
    assert strips[INFLIGHT].empty_cells == 0
    assert strips[V1].empty_cells > 0
    for s in R.strips:
        for row in s.rows:
            assert sum(seg.steps for seg in row) == s.steps


def test_no_evict_never_pauses_and_max_utilization_fills_the_cache():
    ne, mu = KV[NO_EVICT], KV[MAX_UTIL]
    assert ne.pauses == 0 and ne.recomputed_tokens == 0
    assert mu.pauses > 0 and mu.recomputed_tokens > 0
    assert ne.peak_cache_tokens <= KV_TOKENS and mu.peak_cache_tokens <= KV_TOKENS
    assert mu.peak_cache_tokens > ne.peak_cache_tokens
    assert ne.run.mean_s > mu.run.mean_s
    assert (round(ne.run.mean_s, 2), round(ne.run.p99_s, 2)) == (1.57, 3.27)
    assert (mu.pauses, round(mu.run.mean_s, 2)) == (21, 1.37)


def test_a_cache_that_cannot_hold_one_request_is_refused():
    with pytest.raises(ValueError):
        schedule(requests(5, 0, 1), 8, INFLIGHT, kv_tokens=PROMPT_TOKENS, policy=NO_EVICT)


def test_the_route_serves_it_and_names_the_gaps():
    body = TestClient(app).get("/api/generate?level=3").json()
    assert body["config"]["hbmBytesPerS"] == 3_350_000_000_000
    assert "prefill is not modelled" in body["note"]
    assert {r["batchingStrategy"] for r in body["saturated"]} == {V1, INFLIGHT}
