"""What the batch delay buys: a sweep of the engine's own scheduler.

``run_schedule`` (``app/engine.py``) is run unchanged over generated arrival
lists at several request rates and several values of
``max_queue_delay_microseconds``. Each run is reduced to one
``FrontierPoint``: the p50 and p99 latency, the throughput, and the GPU time
spent per request. ``recommend`` picks, for one rate, the delay that costs
the least GPU time per request while its p99 meets a target.

This module is not the trace engine and adds nothing to it. The trace stays
the fixed sequence in ``engine.arrivals()``. The only randomness in the
backend is here, it is always seeded (``random.Random(seed)``, never the
module-level generator), and the same seed gives the same arrivals on every
run. There is no IO and no clock. ``tests/test_frontier.py`` checks all of
that by reading this file's syntax tree.

What the model is, and is not (the README has the long form):

* One model instance. ``run_schedule`` serves one batch at a time, so the
  sweep refuses any other instance count.
* The execution cost is the engine's illustrative ``EXEC_BASE_US +
  EXEC_PER_ITEM_US * batch``. Every figure here inherits it.
* Poisson arrivals are one choice. A second arrival model, bursts shaped
  like the trace's own burst, is swept beside it.
"""

from __future__ import annotations

import math
import random

from .engine import (
    BURST_COUNT,
    EXEC_BASE_US,
    EXEC_PER_ITEM_US,
    INSTANCE_COUNT,
    MAX_BATCH_SIZE,
    run_schedule,
)
from .leveling import L
from .models import (
    FrontierArrivalModel,
    FrontierPick,
    FrontierPoint,
    FrontierResponse,
)
from .presets import EXPLAINS_BY_ID

# --- the default sweep --------------------------------------------------------

#: Mean request rates swept, requests per second. The top one sits below the
#: 1,333.3 a second one instance serves at a full batch of 8, so every run is
#: stable.
RATES: tuple[int, ...] = (300, 600, 900, 1_200)
#: Values of ``max_queue_delay_microseconds`` swept. 0 is Triton's default.
DELAYS_US: tuple[int, ...] = (0, 500, 1_000, 2_000, 4_000)
#: Requests per run.
REQUESTS = 2_000
#: Seed of the Poisson arrivals.
SEED = 7
#: Requests left out of the latency percentiles at the start of a run, while
#: the queue fills from empty. GPU time and batch counts use every request.
WARMUP = 50
#: What the page opens on.
DEFAULT_RATE = 600
DEFAULT_P99_TARGET_MS = 10.0


# --- arrival models -----------------------------------------------------------


def poisson_arrivals(rate_per_s: float, n: int, seed: int) -> list[int]:
    """``n`` arrival times in whole microseconds, with independent
    exponential gaps of mean ``1 / rate_per_s`` seconds.

    The gap is ``-log(1 - u) / rate`` with ``u`` from ``random.Random(seed)``,
    which is what ``Random.expovariate`` computes. It is written out so the
    result depends only on ``Random.random()``, the one sequence Python
    documents as reproducible across versions. Times are cumulative seconds
    rounded to the microsecond.
    """
    if rate_per_s <= 0:
        raise ValueError("rate_per_s must be positive")
    rng = random.Random(seed)
    t = 0.0
    out: list[int] = []
    for _ in range(n):
        t += -math.log(1.0 - rng.random()) / rate_per_s
        out.append(round(t * 1_000_000))
    return out


def burst_arrivals(rate_per_s: float, n: int, burst: int = BURST_COUNT) -> list[int]:
    """``n`` arrivals in bursts of ``burst`` at one instant, the shape of the
    trace's own burst, spaced evenly so the mean rate is ``rate_per_s``.
    Fixed arithmetic, no seed."""
    if rate_per_s <= 0:
        raise ValueError("rate_per_s must be positive")
    return [
        round((i // burst) * burst * 1_000_000 / rate_per_s) for i in range(n)
    ]


# --- one run reduced to one point ---------------------------------------------


def _percentile(sorted_values: list[int], q: float) -> int:
    """The value at rank ``floor(q * (n - 1))`` of an ascending list: an
    observed value, never an interpolation."""
    return sorted_values[int(q * (len(sorted_values) - 1))]


def _require_one_instance(instances: int) -> None:
    if instances != 1:
        raise ValueError(
            f"the sweep models one instance; got {instances}. run_schedule "
            "serves one batch at a time, and idle instances would change "
            "what the delay buys."
        )


def point(
    arrivals: list[int],
    max_batch: int,
    delay_us: int,
    warmup: int = WARMUP,
    *,
    rate_per_s: float = 0.0,
    instances: int = INSTANCE_COUNT,
) -> FrontierPoint:
    """Run the engine's scheduler on ``arrivals`` and reduce the run.

    * ``executions``, ``gpu_us``, ``gpu_us_per_request``, ``mean_batch`` and
      ``throughput_per_s`` count every request, so they agree with the trace
      when ``arrivals`` is the trace's own sequence.
    * ``p50_us`` and ``p99_us`` leave out the first ``warmup`` requests.

    ``rate_per_s`` is a label carried to the point; it changes nothing.
    """
    _require_one_instance(instances)
    n = len(arrivals)
    if not 0 <= warmup < n:
        raise ValueError(f"warmup {warmup} must leave at least one of {n} requests")
    s = run_schedule(arrivals, max_batch, delay_us)
    gpu_us = sum(b.complete_us - b.dispatch_us for b in s.batches)
    latencies = sorted(r.complete_us - r.arrival_us for r in s.requests[warmup:])
    span_us = max(r.complete_us for r in s.requests) - arrivals[0]
    return FrontierPoint(
        rate_per_s=rate_per_s,
        delay_us=delay_us,
        requests=n,
        executions=len(s.batches),
        gpu_us=gpu_us,
        gpu_us_per_request=round(gpu_us / n, 3),
        mean_batch=round(n / len(s.batches), 4),
        p50_us=_percentile(latencies, 0.50),
        p99_us=_percentile(latencies, 0.99),
        throughput_per_s=round(n * 1_000_000 / span_us, 1),
    )


def sweep(
    rates,
    delays,
    max_batch: int,
    n: int = REQUESTS,
    seed: int = SEED,
    *,
    arrival_model: str = "poisson",
    warmup: int = WARMUP,
    instances: int = INSTANCE_COUNT,
) -> list[FrontierPoint]:
    """Every (rate, delay) pair, rates outermost. One arrival list per rate,
    shared by every delay at that rate, so the delays are compared on the
    same requests."""
    _require_one_instance(instances)
    points: list[FrontierPoint] = []
    for rate in rates:
        if arrival_model == "poisson":
            arr = poisson_arrivals(rate, n, seed)
        elif arrival_model == "burst":
            arr = burst_arrivals(rate, n)
        else:
            raise ValueError(f"unknown arrival model {arrival_model!r}")
        for delay in delays:
            points.append(
                point(arr, max_batch, delay, warmup, rate_per_s=rate, instances=instances)
            )
    return points


# --- the recommendation ---------------------------------------------------------


def _recommend_us(
    points: list[FrontierPoint], rate: float, p99_target_us: float
) -> FrontierPoint | None:
    meeting = [
        p for p in points if p.rate_per_s == rate and p.p99_us <= p99_target_us
    ]
    if not meeting:
        return None
    return min(meeting, key=lambda p: (p.gpu_us_per_request, p.delay_us))


def recommend(
    points: list[FrontierPoint], rate: float, p99_target_ms: float
) -> FrontierPoint | None:
    """The delay with the least GPU time per request whose p99 meets the
    target at ``rate``; ties go to the smaller delay. ``None`` when no swept
    delay meets it."""
    return _recommend_us(points, rate, round(p99_target_ms * 1000, 6))


def picks(points: list[FrontierPoint]) -> list[FrontierPick]:
    """``recommend`` written out as a table, so a page can look the answer up
    for any target without the rule being written a second time.

    For each rate the rows are in rising ``from_p99_us``. A target selects the
    last row of its rate whose ``from_p99_us`` it reaches; a target below the
    first row has no answer. The recommendation can only change where the
    target crosses some point's p99, so those values are the only ones tried.
    """
    out: list[FrontierPick] = []
    for rate in dict.fromkeys(p.rate_per_s for p in points):
        of_rate = [p for p in points if p.rate_per_s == rate]
        base = min(of_rate, key=lambda p: p.delay_us)
        last: FrontierPoint | None = None
        for threshold in sorted({p.p99_us for p in of_rate}):
            best = _recommend_us(points, rate, threshold)
            if best is None or best == last:
                continue
            last = best
            out.append(
                FrontierPick(
                    rate_per_s=rate,
                    from_p99_us=threshold,
                    delay_us=best.delay_us,
                    gpu_us_per_request=best.gpu_us_per_request,
                    p99_us=best.p99_us,
                    gpu_saving_pct=round(
                        100 * (1 - best.gpu_us_per_request / base.gpu_us_per_request), 1
                    ),
                    p99_cost_us=best.p99_us - base.p99_us,
                )
            )
    return out


def pick_for(
    table: list[FrontierPick], rate: float, p99_target_us: float
) -> FrontierPick | None:
    """Read ``picks``' table the way the page does."""
    found = None
    for row in table:
        if row.rate_per_s == rate and row.from_p99_us <= p99_target_us:
            found = row
    return found


# --- what GET /api/frontier serves ---------------------------------------------

TITLE = "What the delay buys"

INTRO = L(
    standard=(
        "The trace plays one fixed sequence. This page runs the same "
        "scheduler over many generated ones: four request rates, five "
        "values of the queue delay, 2,000 requests each. Every point is "
        "one run. Left is less GPU time per request, down is a lower 99th "
        "percentile latency. Set a latency target and the page marks the "
        "delay that spends the least GPU time while meeting it."
    ),
    novice=(
        "The main page plays one short list of requests. One list cannot "
        "tell you when holding requests back is worth it, because the "
        "answer depends on how busy the server is. So this page sends the "
        "same model 2,000 requests at each of four speeds, and tries five "
        "lengths of wait each time. Every dot on the chart is one of "
        "those runs. A dot further left used less of the GPU for each "
        "request. A dot lower down answered its slowest requests sooner. "
        "The 99th percentile latency, p99, is the time that 99 requests "
        "in 100 beat. Type the slowest p99 you can accept, and the page "
        "marks the wait that uses the least GPU while staying under it."
    ),
    expert=(
        "run_schedule swept over rate × max_queue_delay, 2,000 requests "
        "per run. x: GPU µs per request. y: p99. The target marks the "
        "cheapest delay that meets it."
    ),
)

COST_NOTE = (
    "Every figure on this page is illustrative. The execution cost, "
    f"{EXEC_BASE_US:,} µs plus {EXEC_PER_ITEM_US:,} µs for each request in "
    "the batch, is this twin's stand-in and not a measurement of any model "
    "or GPU. A real model has to be measured, and NVIDIA's own advice is to "
    "measure with delay 0 first."
)

LIMITS = [
    "One model instance. With several, an idle instance takes a batch at "
    "once and the delay buys something different. The sweep refuses any "
    "other instance count.",
    "Poisson arrivals are a choice, not a claim about real traffic, which "
    "is usually burstier. The second arrival model sends the trace's own "
    "burst shape instead.",
    f"One seed, one run of {REQUESTS:,} requests per point. A p99 from "
    f"{REQUESTS - WARMUP:,} latencies moves with the seed, so read "
    "differences of a few tenths of a millisecond as noise.",
    f"The first {WARMUP} requests of each run are left out of the latency "
    "percentiles while the queue fills from empty. GPU time and batch "
    "counts include them.",
    "No frontend or network time, no queue limit, no priorities, no "
    "preferred batch sizes.",
]

_MODELS: tuple[tuple[str, str, str, int | None], ...] = (
    (
        "poisson",
        "Poisson arrivals",
        "Requests arrive independently at a steady average rate, with "
        f"exponential gaps between them (seed {SEED}). A common textbook "
        "model, chosen for the sweep and not measured from any service.",
        SEED,
    ),
    (
        "burst",
        f"Bursts of {BURST_COUNT}",
        f"The trace's own burst, repeated: {BURST_COUNT} requests at one "
        "instant, then nothing until the next burst, spaced so the average "
        "rate is the same. No randomness.",
        None,
    ),
)


def frontier_response() -> FrontierResponse:
    """The default sweep under both arrival models."""
    models = []
    for model_id, name, description, seed in _MODELS:
        pts = sweep(RATES, DELAYS_US, MAX_BATCH_SIZE, arrival_model=model_id)
        models.append(
            FrontierArrivalModel(
                id=model_id,
                name=name,
                description=description,
                seed=seed,
                points=pts,
                picks=picks(pts),
            )
        )
    return FrontierResponse(
        title=TITLE,
        intro=INTRO,
        explain=EXPLAINS_BY_ID["delay-frontier"],
        cost_note=COST_NOTE,
        limits=LIMITS,
        instance_count=INSTANCE_COUNT,
        max_batch=MAX_BATCH_SIZE,
        exec_base_us=EXEC_BASE_US,
        exec_per_item_us=EXEC_PER_ITEM_US,
        rates=list(RATES),
        delays=list(DELAYS_US),
        requests_per_run=REQUESTS,
        warmup=WARMUP,
        default_rate_per_s=DEFAULT_RATE,
        default_p99_target_ms=DEFAULT_P99_TARGET_MS,
        models=models,
    )
