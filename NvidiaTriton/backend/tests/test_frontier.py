"""The batch-delay sweep (``app/frontier.py``, DCI-034).

The sweep runs the engine's own scheduler, so the first thing pinned is that
it agrees with the trace on the trace's own arrivals. The rest pins the
default sweep's numbers, the recommendation, and that the module's only
impurity is a seeded generator."""

from __future__ import annotations

import ast

import pytest
from fastapi.testclient import TestClient

import app.frontier as frontier_module
from app.engine import (
    BURST_COUNT,
    EXEC_BASE_US,
    EXEC_PER_ITEM_US,
    INSTANCE_COUNT,
    MAX_BATCH_SIZE,
    MAX_QUEUE_DELAY_US,
    arrivals,
    comparison,
    dynamic_run,
    no_delay_run,
    run_schedule,
)
from app.frontier import (
    DEFAULT_P99_TARGET_MS,
    DEFAULT_RATE,
    DELAYS_US,
    RATES,
    REQUESTS,
    SEED,
    WARMUP,
    burst_arrivals,
    frontier_response,
    pick_for,
    picks,
    point,
    poisson_arrivals,
    recommend,
    sweep,
)
from app.leveling import variant_for
from app.main import app as api
from app.presets import EXPLAINS_BY_ID
from twinkit.testing import IMPURE_MODULES

CLIENT = TestClient(api)
POINTS = sweep(RATES, DELAYS_US, MAX_BATCH_SIZE)
BY = {(p.rate_per_s, p.delay_us): p for p in POINTS}

# The table in duet_claw_improvements/DCI-034, computed when the spec was
# written: (rate, delay) -> (p99 ms, GPU µs per request, mean batch).
SPEC_TABLE = {
    (300, 0): (6.40, 2080, 1.27),
    (300, 2000): (6.91, 1700, 1.67),
    (300, 4000): (8.50, 1388, 2.25),
    (600, 0): (8.88, 1504, 1.99),
    (600, 2000): (8.86, 1307, 2.48),
    (600, 4000): (9.91, 1073, 3.49),
    (900, 0): (12.42, 1083, 3.43),
    (900, 4000): (12.20, 909, 4.89),
    (1200, 0): (17.56, 820, 6.25),
    (1200, 4000): (17.61, 795, 6.78),
}


# --- the sweep and the trace agree --------------------------------------------


def test_point_on_the_fixed_arrivals_is_the_readmes_19_executions_and_72_ms():
    p = point(arrivals(), MAX_BATCH_SIZE, MAX_QUEUE_DELAY_US)
    assert p.executions == 19
    assert p.gpu_us == 72_000
    # And they are the trace's own run, not a second calculation that
    # happens to agree.
    s = dynamic_run()
    assert p.executions == len(s.batches)
    assert p.gpu_us == sum(b.complete_us - b.dispatch_us for b in s.batches)
    row = next(r for r in comparison() if r.id == "dynamic")
    assert (row.executions, row.gpu_busy_us) == (p.executions, p.gpu_us)


def test_point_with_delay_0_is_the_readmes_20_executions_and_74_ms():
    p = point(arrivals(), MAX_BATCH_SIZE, 0)
    assert (p.executions, p.gpu_us) == (20, 74_000)
    assert p.executions == len(no_delay_run().batches)


# --- the default sweep --------------------------------------------------------


def test_seed_7_reproduces_the_specs_table():
    """Within rounding: the spec prints p99 to 0.01 ms, GPU time to 1 µs and
    mean batch to 0.01."""
    assert SEED == 7 and REQUESTS == 2_000
    for (rate, delay), (p99_ms, gpu, batch) in SPEC_TABLE.items():
        p = BY[(rate, delay)]
        where = f"rate {rate}, delay {delay}"
        assert p.p99_us / 1000 == pytest.approx(p99_ms, abs=0.0051), where
        assert p.gpu_us_per_request == pytest.approx(gpu, abs=0.5), where
        assert p.mean_batch == pytest.approx(batch, abs=0.0051), where


def test_the_default_sweep_is_pinned():
    """Every cell, exactly: (p99 µs, GPU µs per request, executions)."""
    got = {k: (p.p99_us, p.gpu_us_per_request, p.executions) for k, p in BY.items()}
    assert got == {
        (300, 0): (6400, 2080.0, 1580),
        (300, 500): (6609, 1965.0, 1465),
        (300, 1000): (6400, 1871.0, 1371),
        (300, 2000): (6905, 1700.0, 1200),
        (300, 4000): (8500, 1388.0, 888),
        (600, 0): (8881, 1504.0, 1004),
        (600, 500): (8962, 1463.0, 963),
        (600, 1000): (8997, 1421.0, 921),
        (600, 2000): (8855, 1307.0, 807),
        (600, 4000): (9913, 1073.0, 573),
        (900, 0): (12424, 1083.0, 583),
        (900, 500): (11919, 1075.0, 575),
        (900, 1000): (12340, 1068.0, 568),
        (900, 2000): (12536, 1026.0, 526),
        (900, 4000): (12204, 909.0, 409),
        (1200, 0): (17564, 820.0, 320),
        (1200, 500): (17289, 820.0, 320),
        (1200, 1000): (17436, 819.0, 319),
        (1200, 2000): (17554, 815.0, 315),
        (1200, 4000): (17611, 795.0, 295),
    }


def test_gpu_time_per_request_never_rises_with_the_delay():
    for rate in RATES:
        row = [BY[(rate, d)] for d in sorted(DELAYS_US)]
        for a, b in zip(row, row[1:]):
            assert b.gpu_us_per_request <= a.gpu_us_per_request, (
                f"seed {SEED}, rate {rate}/s: GPU time per request rises from "
                f"{a.gpu_us_per_request} µs at delay {a.delay_us} to "
                f"{b.gpu_us_per_request} µs at delay {b.delay_us}"
            )


def test_gpu_time_per_request_is_the_cost_line_over_the_mean_batch():
    """The explain entry's equation, on every point: total GPU time is
    base × executions + per-item × requests."""
    for p in POINTS:
        assert p.gpu_us == EXEC_BASE_US * p.executions + EXEC_PER_ITEM_US * p.requests
        assert p.gpu_us_per_request == pytest.approx(
            EXEC_PER_ITEM_US + EXEC_BASE_US / (p.requests / p.executions), abs=0.001
        )
    eq = EXPLAINS_BY_ID["delay-frontier"].equation
    assert f"{EXEC_PER_ITEM_US / 1000} ms + {EXEC_BASE_US // 1000} ms" in eq


def test_the_delay_barely_moves_throughput_on_one_instance():
    """The misreading the page corrects: at every rate the served rate is
    the offered rate whatever the delay."""
    for rate in RATES:
        rates = [BY[(rate, d)].throughput_per_s for d in DELAYS_US]
        assert max(rates) - min(rates) < 0.005 * rate, (rate, rates)


def test_the_saving_shrinks_as_load_grows():
    def saving(rate):
        return 1 - BY[(rate, 4000)].gpu_us_per_request / BY[(rate, 0)].gpu_us_per_request

    assert saving(600) == pytest.approx(0.29, abs=0.005)  # the spec's 29 %
    assert saving(300) > saving(600) > saving(900) > saving(1200)
    assert saving(1200) < 0.05


def test_every_request_is_served_and_none_is_held_past_its_delay():
    for rate in RATES:
        arr = poisson_arrivals(rate, REQUESTS, SEED)
        for delay in DELAYS_US:
            s = run_schedule(arr, MAX_BATCH_SIZE, delay)
            assert all(r.complete_us > r.arrival_us and not r.dropped for r in s.requests)
            assert max(r.hold_us for r in s.requests) <= delay


# --- the recommendation ---------------------------------------------------------


def test_recommend_at_600_per_second():
    assert recommend(POINTS, 600, 10.0).delay_us == 4000
    assert recommend(POINTS, 600, 9.0).delay_us == 2000
    assert recommend(POINTS, 600, 5.0) is None


def test_recommend_is_the_cheapest_point_that_meets_the_target():
    for rate in RATES:
        for target_ms in (6.0, 7.0, 9.0, 10.0, 12.3, 13.0, 18.0, 30.0):
            got = recommend(POINTS, rate, target_ms)
            ok = [BY[(rate, d)] for d in DELAYS_US if BY[(rate, d)].p99_us <= target_ms * 1000]
            if not ok:
                assert got is None
                continue
            assert got.gpu_us_per_request == min(p.gpu_us_per_request for p in ok)
            assert got.p99_us <= target_ms * 1000


def test_a_tie_goes_to_the_smaller_delay():
    # 1,200 a second: delays 0 and 500 both cost 820 µs per request.
    assert BY[(1200, 0)].gpu_us_per_request == BY[(1200, 500)].gpu_us_per_request
    two = [BY[(1200, 500)], BY[(1200, 0)]]
    assert recommend(two, 1200, 30.0).delay_us == 0


def test_the_pick_table_answers_exactly_as_recommend_does():
    """The page looks the recommendation up in ``picks``. For every target
    from 0 to 30 ms in steps of 1 µs around each threshold and 0.1 ms
    elsewhere, the lookup and the rule agree."""
    table = picks(POINTS)
    targets = {t * 100 for t in range(0, 301)}
    for p in POINTS:
        targets |= {p.p99_us - 1, p.p99_us, p.p99_us + 1}
    for rate in RATES:
        for target_us in sorted(targets):
            want = recommend(POINTS, rate, target_us / 1000)
            got = pick_for(table, rate, target_us)
            assert (got.delay_us if got else None) == (want.delay_us if want else None), (
                rate,
                target_us,
            )
            if got:
                base = BY[(rate, 0)]
                assert got.p99_us == want.p99_us
                assert got.p99_cost_us == want.p99_us - base.p99_us
                assert got.gpu_saving_pct == pytest.approx(
                    100 * (1 - want.gpu_us_per_request / base.gpu_us_per_request), abs=0.05
                )


# --- the risks are requirements ---------------------------------------------------


def test_any_instance_count_but_one_is_refused():
    assert INSTANCE_COUNT == 1
    for n in (0, 2, 4):
        with pytest.raises(ValueError, match="one instance"):
            sweep(RATES, DELAYS_US, MAX_BATCH_SIZE, instances=n)
        with pytest.raises(ValueError, match="one instance"):
            point(arrivals(), MAX_BATCH_SIZE, 0, instances=n)


def test_the_burst_model_is_the_traces_own_burst_at_the_same_mean_rate():
    for rate in RATES:
        arr = burst_arrivals(rate, REQUESTS)
        assert len(arr) == REQUESTS and arr == sorted(arr)
        for i in range(0, REQUESTS, BURST_COUNT):
            assert len(set(arr[i : i + BURST_COUNT])) == 1
        period = arr[BURST_COUNT] - arr[0]
        assert period == pytest.approx(BURST_COUNT * 1_000_000 / rate, abs=1)


def test_under_bursts_the_delay_buys_nothing():
    """Sixteen at one instant fill two batches of 8 at once, so the batcher
    never holds and every delay gives the same run. Poisson is one choice;
    this is what another one says."""
    pts = sweep(RATES, DELAYS_US, MAX_BATCH_SIZE, arrival_model="burst")
    assert {(p.gpu_us_per_request, p.p99_us, p.mean_batch) for p in pts} == {
        (750.0, 12_000, 8.0)
    }
    for row in picks(pts):
        assert row.delay_us == 0 and row.gpu_saving_pct == 0.0


def test_an_unknown_arrival_model_is_refused():
    with pytest.raises(ValueError, match="unknown arrival model"):
        sweep(RATES, DELAYS_US, MAX_BATCH_SIZE, arrival_model="uniform")


def test_warmup_trims_the_percentiles_only():
    arr = poisson_arrivals(600, REQUESTS, SEED)
    a = point(arr, MAX_BATCH_SIZE, 2000, warmup=0)
    b = point(arr, MAX_BATCH_SIZE, 2000, warmup=WARMUP)
    assert (a.executions, a.gpu_us, a.mean_batch) == (b.executions, b.gpu_us, b.mean_batch)
    assert a.p99_us != b.p99_us  # this seed's first 50 requests do matter
    with pytest.raises(ValueError, match="warmup"):
        point(arrivals(), MAX_BATCH_SIZE, 0, warmup=len(arrivals()))


# --- seeded, and otherwise pure ---------------------------------------------------


def test_poisson_arrivals_are_seeded_and_plausible():
    a = poisson_arrivals(600, REQUESTS, SEED)
    assert a == poisson_arrivals(600, REQUESTS, SEED)
    assert a != poisson_arrivals(600, REQUESTS, SEED + 1)
    assert a == sorted(a) and all(isinstance(t, int) for t in a)
    assert a[:3] == [652, 925, 2679]
    # The mean rate of 2,000 exponential gaps is within a few percent.
    assert REQUESTS * 1_000_000 / a[-1] == pytest.approx(600, rel=0.05)


def test_the_sweep_is_deterministic():
    assert sweep(RATES, DELAYS_US, MAX_BATCH_SIZE) == POINTS
    assert frontier_response() == frontier_response()


def test_the_only_impurity_is_a_seeded_generator():
    """``twinkit.testing.assert_engine_is_pure`` bans ``random`` outright,
    which is right for an engine and wrong for this module by design. So the
    same check is made here with ``random`` allowed, plus a stricter one:
    the only thing taken from ``random`` is ``random.Random(<seed>)``."""
    tree = ast.parse(open(frontier_module.__file__, encoding="utf-8").read())
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])
    assert not imported & (IMPURE_MODULES - {"random"})
    assert "random" in imported
    # No ``from random import ...`` and no alias: every use is ``random.X``.
    assert not any(
        isinstance(n, ast.ImportFrom) and n.module == "random" for n in ast.walk(tree)
    )
    uses = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Attribute)
        and isinstance(n.value, ast.Name)
        and n.value.id == "random"
    ]
    assert uses and all(u.attr == "Random" for u in uses)
    calls = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Call) and n.func in uses
    ]
    assert len(calls) == len(uses)
    assert all(len(c.args) == 1 and not c.keywords for c in calls), "unseeded Random()"


# --- the route --------------------------------------------------------------------


def test_the_route_serves_the_default_sweep():
    body = CLIENT.get("/api/frontier").json()
    assert body["rates"] == list(RATES) and body["delays"] == list(DELAYS_US)
    assert body["instanceCount"] == 1 and body["maxBatch"] == MAX_BATCH_SIZE
    assert (body["requestsPerRun"], body["warmup"]) == (REQUESTS, WARMUP)
    assert body["defaultRatePerS"] == DEFAULT_RATE
    assert body["defaultP99TargetMs"] == DEFAULT_P99_TARGET_MS
    assert [m["id"] for m in body["models"]] == ["poisson", "burst"]
    poisson = body["models"][0]
    assert poisson["seed"] == SEED and body["models"][1]["seed"] is None
    assert len(poisson["points"]) == len(RATES) * len(DELAYS_US)
    assert poisson["points"] == [p.model_dump(by_alias=True) for p in POINTS]
    # camelCase on the wire, as types.ts reads it.
    assert set(poisson["points"][0]) == {
        "ratePerS", "delayUs", "requests", "executions", "gpuUs",
        "gpuUsPerRequest", "meanBatch", "p50Us", "p99Us", "throughputPerS",
    }
    assert set(poisson["picks"][0]) == {
        "ratePerS", "fromP99Us", "delayUs", "gpuUsPerRequest", "p99Us",
        "gpuSavingPct", "p99CostUs",
    }


def test_the_page_says_the_cost_line_is_illustrative_and_poisson_is_a_choice():
    body = CLIENT.get("/api/frontier").json()
    assert "illustrative" in body["costNote"]
    assert f"{EXEC_BASE_US:,} µs" in body["costNote"]
    assert f"{EXEC_PER_ITEM_US:,} µs" in body["costNote"]
    limits = " ".join(body["limits"])
    assert "One model instance" in limits
    assert "Poisson arrivals are a choice" in limits
    assert f"first {WARMUP} requests" in limits
    assert "—" not in body["costNote"] + limits + body["intro"]
    # The counts the prose states are the sweep's own.
    assert (len(RATES), len(DELAYS_US), f"{REQUESTS:,}") == (4, 5, "2,000")
    assert "four request rates, five values" in body["intro"]
    assert "2,000 requests each" in body["intro"]
    assert f"{REQUESTS - WARMUP:,} latencies" in limits
    burst = body["models"][1]
    assert f"Bursts of {BURST_COUNT}" == burst["name"]
    assert "not measured from any service" in body["models"][0]["description"]


def test_the_explain_entry_is_leveled_at_1_3_and_5():
    entry = EXPLAINS_BY_ID["delay-frontier"]
    assert entry.title == "What the delay buys"
    texts = {lv: variant_for(entry.explanation, lv) for lv in (1, 3, 5)}
    assert len(set(texts.values())) == 3
    assert len(texts[1]) > len(texts[3]) > len(texts[5])
    assert all("—" not in t for t in texts.values())
    for lv in (1, 3, 5):
        body = CLIENT.get(f"/api/frontier?level={lv}").json()
        assert body["explain"]["explanation"] == texts[lv]
        served = {e["id"]: e for e in CLIENT.get(f"/api/explain?level={lv}").json()}
        assert served["delay-frontier"]["explanation"] == texts[lv]
    intros = {lv: CLIENT.get(f"/api/frontier?level={lv}").json()["intro"] for lv in (1, 3, 5)}
    assert len(intros[1]) > len(intros[3]) > len(intros[5])


def test_the_numbers_do_not_change_with_the_reading_level():
    base = CLIENT.get("/api/frontier?level=3").json()["models"]
    for lv in (1, 2, 4, 5):
        assert CLIENT.get(f"/api/frontier?level={lv}").json()["models"] == base
