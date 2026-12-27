# DCI-203 Deadline or buffer in NvidiaJetsonAGXThor: with 3.1 ms of slack a 4 % spread in inference time misses about one 50 ms tick in 33, NVIDIA's default 120W mode misses nine in ten if inference is GPU-bound, and the model's own 40-action chunks turn the per-tick deadline into a 38-tick buffer, where re-planning every second tick never runs dry in any power mode, cuts average module power from 101.5 to 72.8 W, and costs 25 ms of observation age

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-11

## Summary

The Thor twin's verdict is a single number: the cycle's work is 46.9 ms
against a 50 ms period, so the loop closes by 3,100 µs, and its power
table says the 90W and 70W modes do not fit. Both statements are true of
one design, the synchronous loop that runs the whole model every tick and
uses its answer before the next tick. Two things the twin already carries
make that verdict incomplete. First, 3.1 ms is 6.2 % of the period, and
any spread in inference time turns "fits" into a miss rate. Second, the
model NVIDIA times (GR00T N1.7) returns 40 future actions per call
(`ACTIONS_PER_CHUNK = 40`), so the robot can keep acting from the last
chunk while the next one is computed. Then the deadline is no longer one
tick but the length of what is left in the buffer, and the real costs move
to how old the observation behind each action is and how much energy the
GPU spends. This item builds that model, proves its three main results,
and gives the twin a table that says, for each power mode and re-plan
interval, whether the loop runs dry, how stale its actions are, and what
it draws.

## The model (twin constants; spread and chunk timing are estimates)

- Period T = 50 ms. Non-inference work W₀ = 7.0 ms (tick 0.5, sense 2.0,
  ingest 1.5, check 2.0, actuate 1.0), inference X: 13.6 + 26.3 = 39.9 ms
  in MAXN (NVIDIA's figure). Stage watts from the engine (inference 118
  and 112 W, idle slack 42 W).
- Spread: X = 39.9 · e^(σZ), Z standard normal, σ unknown (estimate;
  NVIDIA publishes a single figure). Table for σ = 0.02, 0.04, 0.08.
- Power modes: the twin's cap model (`t' = t · watts / cap` for stages
  above the cap) gives 39.9 ms at 130 and 120 W, 50.56 ms at 90 W and
  65.01 ms at 70 W. NVIDIA's 120W mode caps the GPU at 1,386 MHz against
  1,575 MHz in MAXN (the twin's own copy says so); if inference is
  GPU-bound it scales to 39.9 × 1,575 / 1,386 = 45.34 ms. Both readings
  are carried.
- Synchronous design (today's trace): miss when W₀ + X > T, that is X >
  43.0 ms.
- Chunked design: the model is called every h ticks on the newest
  observation and returns H = 40 actions spaced one tick apart (assumed;
  NVIDIA states the horizon, not its spacing). The new chunk is usable
  after d = ⌈(4.0 + X + 2.0) / T⌉ ticks; it replaces the old one at that
  tick and its first d actions are skipped as stale. The old chunk still
  holds H − h actions when the new call starts, so the loop runs dry only
  if 4.0 + X + 2.0 > (H − h) · T. The GPU's duty is X / (h · T), and calls
  cannot overlap, so h · T must exceed 4.0 + X.
- Observation age of an executed action: d · T plus its position in the
  executed run, mean d · T + (h − 1) · T / 2, maximum d · T + (h − 1) · T.

### Three results to prove in the spec

1. **The synchronous miss rate is a tail probability, not a verdict:**
   P(miss) = 1 − Φ(ln(43.0 / 39.9) / σ). At σ = 0.04 it is 3.07 % (a
   seeded simulation, seed 203, 200,000 draws, gives 3.04 %), one miss in
   about 33 ticks, 0.61 a second; two in a row about 68 times an hour if
   misses are independent. Show which way correlation (thermal state,
   scene complexity) moves the run length.
2. **The buffer cannot run dry for any h ≤ 38 in any listed mode:** the
   worst case is 70 W, where 6 + 65.0 ms against (40 − h) · 50 ms ≥ 100 ms
   leaves a margin of more than 42 standard deviations at σ = 0.08 for h =
   2. So the deadline that matters becomes a throughput condition (h · T >
   4 + X), and h = 1 is feasible only where X < 46 ms.
3. **Energy per second falls as 1/h for the inference share only:** E(h) /
   (h · T) = [h · 396.5 mJ + 4,550.4 mJ + idle · 42 W] / (h · T), so
   average power has a floor set by the non-inference stages and the idle
   draw, and doubling h past 4 saves little while adding 50 ms of mean age
   each time.

## Results (deterministic scratch script; σ, chunk spacing and idle watts are estimates)

Synchronous loop, probability of a missed tick:

| σ | MAXN (39.9 ms) | 120W, GPU-bound (45.34 ms) |
|---|---|---|
| 0.02 | 0.009 % (one in ~10,900 ticks, ~9 min) | 99.6 % |
| 0.04 | 3.07 % (one in 33 ticks) | 90.7 % |
| 0.08 | 17.5 % (one in 6 ticks) | 74.6 % |

Chunked loop, σ = 0.04 (underrun probability is below 10⁻¹⁰⁰ in every
row, so it is not listed):

| Mode (inference) | h | GPU duty | Average module power | Mean / max observation age |
|---|---|---|---|---|
| MAXN or 120W, twin model (39.9 ms) | 1 | 0.80 | 101.5 W (today's trace) | 50 / 50 ms |
| same | 2 | 0.40 | 72.8 W | 75 / 100 ms |
| same | 4 | 0.20 | 58.4 W | 125 / 200 ms |
| 120W, GPU-bound (45.34 ms) | 1 | 0.91 | not computed (step 6) | 100 / 100 ms |
| same | 2 | 0.45 | not computed (step 6) | 125 / 150 ms |
| 90W (50.56 ms) | 1 | does not run (calls overlap) | — | — |
| 90W | 2 | 0.51 | 68.3 W | 125 / 150 ms |
| 70W (65.01 ms) | 2 | 0.65 | 62.3 W | 125 / 150 ms |
| 70W | 4 | 0.33 | 53.2 W | 175 / 250 ms |
| MAXN, NVIDIA's rollout default (16 actions executed per call) | 16 | 0.05 | 47.6 W | 425 / 800 ms |

The synchronous trace's own observation age is 45.9 ms (the observation
taken at 4.0 ms is acted on at 45.9 ms); the chunked h = 1 row rounds that
up to the next tick.

The point for the twin: "fits 50 ms by 3.1 ms" is a statement about one
design. With the chunks the model already returns, the robot does not
miss ticks in any of NVIDIA's power modes, and the choice becomes how
stale an action it will accept against how much battery it spends. The
90W and 70W rows the power table marks "does not fit" run at h = 2.

## Current state

- `NvidiaJetsonAGXThor/backend/app/engine.py`: `PERIOD_US = 50_000`,
  `ACTIONS_PER_CHUNK = 40`, the stage list with watts, `work_us`,
  `work_us_at_cap`, `power_modes()` (90W and 70W marked as not fitting),
  `missed()` on the cumulative ledger.
- The README already says, as the twin's own reading, that a 40-action
  chunk "of which NVIDIA's rollout default executes 16 per call" keeps
  the joint drives supplied past one period. Nothing models that: the
  trace, the deadline counter and the power table all assume one model
  call per tick. NVIDIA's default is therefore the h = 16 row above, not
  the trace's h = 1.
- `future_enhancements/51`'s `loop-overruns` scenario (N1.6 at 92 ms)
  counts a miss under the synchronous design; this item gives the chunked
  reading of the same scenario.

## Data model

- `backend/app/chunking.py` (pure): `sync_miss_probability(sigma, X)`,
  `chunk_plan(h, X, horizon=40)` returning duty, d, ages, underrun bound
  and average watts from the engine's stage list, and `plan_table(...)`.
- `LoopArithmetic` gains an optional `chunking` block; the trace, both
  hero counters and the golden digest stay unchanged.

## Implementation steps

1. Read NVIDIA's GR00T N1.7 deployment material and the Jetson AI Lab
   recipe for the rollout default the README cites (16 executed per
   call), the action rate (actions per second, not only the horizon of
   40), any published latency spread, and how its client executes chunks
   (synchronous, or asynchronous with a queue). Record what is stated and
   replace the "one tick apart" assumption if the rate differs.
2. Write the proofs of the three results in
   `NvidiaJetsonAGXThor/spec_chunking.md`, including the correlated-miss
   case (a two-state Markov chain for "hot" and "cool" inference) and its
   effect on runs of misses.
3. Write an independent `tools/thor_chunk_tables.py` that reproduces both
   tables, with the seeded simulation (seed 203) beside the closed form.
4. Implement `chunking.py` with both tables pinned, reading stage times
   and watts from the engine, never re-typing them.
5. Add a "re-plan every h ticks" control and the table to the arithmetic
   block, labelled with which numbers are NVIDIA's and which are the
   twin's estimates.
6. Fill the 120W GPU-bound power row by computing the energy with the
   clock-scaled stage times, and state whether the twin's cap model or the
   clock reading is used by default.

## Acceptance criteria

- Default trace, both hero counters (`deadlinesMissed`,
  `networkHopsInLoop`) and the golden digest unchanged.
- `sync_miss_probability(0.04, 39.9)` = 0.0307 ± 0.0001, and the seeded
  simulation within 0.002 of it.
- `chunk_plan(1, 39.9)` reproduces today's 101.54 W; `chunk_plan(2,
  39.9)` gives 72.80 W; 90W h = 1 is reported infeasible.
- Every table cell traces to an engine constant or a labelled estimate.

## Effort estimate with reasoning

XL, deep reasoning: three proofs, a correlated-miss extension, an
independent table script, and careful reading of how GR00T actually
executes chunks, before a small amount of code. The wording must keep the
twin's existing lesson (the loop closes on the robot) intact while adding
that the deadline depends on the design.

## Risks

- If GR00T's 40 actions are spaced faster than one per 50 ms tick, the
  buffer is shorter and the underrun margin shrinks; the tables must be
  re-run with the real rate.
- A log-normal spread with one σ understates rare long stalls (memory
  contention, thermal throttling); the spec should show a heavier-tailed
  case.
- Staleness has a cost only a task model can price; this item reports age
  and does not invent a penalty.

## Status history

- 2026-12-11: Proposed (00:00 ET slot). Stage times and watts from the
  unchanged engine on `add-ai-factory-twins` 5a22ed8; tables from a
  deterministic scratch script (seed 203). First catalog item for
  NvidiaJetsonAGXThor beyond DCI-020's trace verdict.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
