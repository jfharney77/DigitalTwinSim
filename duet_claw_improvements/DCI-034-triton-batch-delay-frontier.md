# DCI-034 What the Triton batch delay actually buys: GPU time per request against p99

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

Add a pure sweep to the NvidiaTriton twin that runs its own scheduler,
`run_schedule`, over seeded random arrivals at several request rates and
several values of `max_queue_delay_microseconds`, and reports for each pair
the p99 latency, the throughput and the **GPU time spent per request**. From
that table it draws the frontier and recommends the delay that saves the
most GPU time under a p99 target. The result corrects an easy misreading:
on one instance the delay barely changes throughput, because a busy queue
batches by itself. What the delay buys at moderate load is GPU time per
request (room for other models, or energy), and the price is latency.

## Motivation

- The twin's README already says "most of the gain is the batching, not the
  delay" for its one fixed sequence of 68 requests. It never shows how that
  depends on load, so a reader cannot tell when a delay is worth setting.
- `run_schedule(arrival_times, max_batch, delay_us, max_queue_size)` in
  `NvidiaTriton/backend/app/engine.py` is already pure and takes any arrival
  list, so the sweep needs no new scheduler.
- Worked while writing this spec, with the twin's own constants
  (`EXEC_BASE_US = 2,000`, `EXEC_PER_ITEM_US = 500`, `MAX_BATCH_SIZE = 8`, one
  instance) and 2,000 Poisson arrivals per rate (seed 7):

  | Rate (req/s) | Delay (µs) | p99 (ms) | GPU µs per request | Mean batch |
  |---|---|---|---|---|
  | 300 | 0 | 6.40 | 2,080 | 1.27 |
  | 300 | 2,000 | 6.91 | 1,700 | 1.67 |
  | 300 | 4,000 | 8.50 | 1,388 | 2.25 |
  | 600 | 0 | 8.88 | 1,504 | 1.99 |
  | 600 | 2,000 | 8.86 | 1,307 | 2.48 |
  | 600 | 4,000 | 9.91 | 1,073 | 3.49 |
  | 900 | 0 | 12.42 | 1,083 | 3.43 |
  | 900 | 4,000 | 12.20 | 909 | 4.89 |
  | 1,200 | 0 | 17.56 | 820 | 6.25 |
  | 1,200 | 4,000 | 17.61 | 795 | 6.78 |

  At 600 requests per second a 4 ms delay cuts GPU time per request by 29 %
  for about 1 ms more p99. At 1,200 it changes almost nothing, because the
  queue is already full when the instance frees. On evenly spaced arrivals
  the same sweep showed no throughput gain from the delay at any rate, while
  batching off collapsed at 1,200 per second (365 served per second, p99
  about 661 ms) against 1,181 per second with batching and no delay.
- `future_enhancements/27` proposes graded labs on this twin where a learner
  picks delay and batch size. This item is the answer key those labs would
  need: the frontier the learner's choice is measured against. It does not
  build the labs.

## Current state

- `NvidiaTriton/backend/app/engine.py`: `run_schedule`, the fixed
  `arrivals()` (4 lone, 48 stream, 16 burst), `dynamic_run`, `single_run`,
  `no_delay_run`, `comparison()`; deterministic and pure.
- Frontend: `BatchControls.tsx`, `BatchCounters.tsx`, `PipelineView.tsx`.
- No sweep, load curve or latency distribution anywhere in the twin.

## Proposed design

New module `NvidiaTriton/backend/app/frontier.py`, pure:

```python
def poisson_arrivals(rate_per_s: float, n: int, seed: int) -> list[int]
    # random.Random(seed).expovariate; rounded to whole microseconds
def point(arrivals, max_batch, delay_us, warmup: int = 50) -> FrontierPoint
    # p50, p99, throughput, gpu_us_per_request, mean_batch
def sweep(rates, delays, max_batch, n=2000, seed=7) -> list[FrontierPoint]
def recommend(points, rate, p99_target_ms) -> FrontierPoint | None
    # the delay with least GPU time per request whose p99 meets the target;
    # ties go to the smaller delay
```

`FrontierPoint` is a pydantic model in `models.py` (camelCase like the rest;
check the JSON keys by hand against `types.ts`, per CLAUDE.md's gotcha).

Randomness is seeded and lives only in `frontier.py`, which is not the trace
engine; the trace stays the fixed sequence. A route `GET /api/frontier`
returns the default sweep (rates 300, 600, 900, 1,200; delays 0, 500, 1,000,
2,000, 4,000 µs). In the static build it is a precomputed JSON like the
other routes.

Frontend: a small chart on the twin's page, GPU µs per request on the x axis
and p99 on the y axis, one line per rate with points labelled by delay, plus
a "p99 target" input that highlights `recommend`'s pick. Use twin-ui's chart
components from the Visual set (`packages/twin-ui/src/components/charts/`)
rather than a new chart.

## Implementation steps

1. Write `frontier.py` and `FrontierPoint`; tests below.
2. Add the route and register it in the static build.
3. Add the chart and target input to the twin's page.
4. One leveled explain entry: "what the delay buys".

## Acceptance criteria

- `point` on the twin's fixed `arrivals()` with delay 2,000 reproduces the
  README's 19 executions and 72 ms of GPU time (the sweep and the trace agree).
- With seed 7, the sweep reproduces this spec's table within rounding.
- For every rate, GPU µs per request is non-increasing as the delay grows from
  0 to 4,000 µs (tested on the default sweep; if a seed breaks it, the test
  says which point).
- `recommend(points, 600, 10.0)` returns delay 4,000 µs; with a 9.0 ms target
  it returns 2,000 µs.
- The default trace and its tests are unchanged.

## Effort estimate with reasoning

**M (about 4 to 6 hours).** The scheduler exists; the work is a small pure
module, a route, one chart built from shared components, and tests. The
acceptance numbers were computed while writing this spec, which removes
most of the guesswork.

## Risks

- **One instance only.** With several instances (`INSTANCE_COUNT`), idle
  instances change the picture; the sweep should refuse other counts until
  the scheduler supports them.
- **Poisson is a choice.** Real traffic is burstier. Offer the twin's own
  burst pattern as a second arrival model rather than claiming Poisson is
  typical.
- **The execution-cost line is illustrative.** `2,000 + 500 × batch` µs is
  the twin's own stand-in; the frontier inherits it and must say so.

## Status history

- 2026-12-04: Proposed. Sweep run against the twin's `run_schedule` while
  writing the spec.
- 2026-12-05 04:00 ET check: still Proposed. `bf67a14` added the Triton
  failure scenario (`overflow.py`, a full queue refusing requests), a
  batching-off counterfactual map (`counterfactual.py`) and hero counters in
  `viz.py`. None sweeps the batch delay; the frontier remains unbuilt. The
  sweep should run on the default route only, so the scenario's pinned digest
  is unaffected.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `NvidiaTriton/backend/app/frontier.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Chart is local SVG.
