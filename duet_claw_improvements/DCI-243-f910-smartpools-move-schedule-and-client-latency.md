# DCI-243 When DellPowerScaleF910's 90 TB SmartPools move can run: a queueing model where the job takes a share of the bottleneck pool and clients see the rest, so a 5 ms 99th-percentile read target allows only a pause by day and MEDIUM impact by night, finishing in about 6.9 hours of one night, while HIGH breaks the target even at night and LOW by day takes three days (estimates)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-12

## Summary

The F910 twin's `move` step says the SmartPools job "moves the
directory's 90 TB with every file open" and makes it the longest stage,
but every duration is illustrative and nothing says what the move costs
the people reading `/ifs/ai/training` while it runs, or when it can run.
Those are the questions an administrator actually has: which Job Engine
impact level, which hours, and how long until the data is on the new
pool.

This item builds a small, physically grounded model:

- the move's **throughput** is limited by whichever pool is slower for
  its side of the work (reads from the F600 pool, protected writes to
  the F910 pool);
- the Job Engine's **impact level** gives the job a share φ of that
  bottleneck;
- clients share what is left, so their **read latency** follows a
  queueing law in (client load + φ);
- a **scheduler** picks, hour by hour, the highest impact level that
  keeps client latency under a target, and the completion time follows.

Every rate in it is an assumption (Dell publishes no per-node job
throughput or impact fractions), so the item's value is the shape and
the decision rule, with numbers labelled as estimates.

## Motivation

- The twin's thesis is that data reaches a new pool by policy, with
  files open. The cost of "files open" is latency, and that cost is
  what decides when the job runs. Without it the move is a free arrow.
- Dell's own default (the SmartPools job at 10 p.m. daily, per H8321.29
  as the twin quotes) is an implicit answer to the scheduling question;
  the model shows why a night window and a moderate level fit.
- It is a reusable pattern: any "background job versus foreground
  clients" story in the repo (PowerScale, PowerStore, Data Domain
  cleaning) can use the same share-and-queue model.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerScaleF910/backend/app/engine.py` and `scenarios.py`: the
  seven-step `three-nodes` trace (`running → rack → join → pool →
  policy → move → tiered`) and `single-node`; `moves` carries selected
  and moved TB (0, 40, 90); `cycleCost` makes `move` the unique longest
  stage; durations are illustrative.
- `ExpandState` has pools (F600: 4 nodes × 8 × 7.68 TB, illustrative;
  F910: 3 nodes × 24 × 15.36 TB), `usableTb`, `usedPercent`; no rates,
  no clients' latency, no time of day.
- The README's sourced list includes "the SmartPools job runs daily at
  10 p.m. by default, keeps all data available" and protection +2d:1n.

## Model

### 1. Logical move rate

Let the job's full-speed logical rate (TB/h of file data moved) be

R_max = min(R_read, R_write / a)

- R_read = n_src × r_read, the source pool's read rate: 4 F600 nodes ×
  4 GB/s (assumed per-node sustained read for the job) = 16 GB/s.
- R_write = n_dst × r_write, the target pool's physical write rate: 3
  F910 nodes × 6 GB/s (assumed) = 18 GB/s.
- a = write amplification of +2d:1n on a 3-node pool. The twin's own
  derivation allows at most two stripe units per node, so a stripe on
  N = 3 nodes is 2N = 6 units, 2 of them parity: a = 6/4 = 1.5. (So
  90 TB of file data is 135 TB written.)

R_max = min(16, 18 / 1.5) = 12 GB/s, write-bound on the new pool. The
back-end network (2 × 100 GbE per node, 25 GB/s line rate each, from
the twin's sourced list) is not the bound at these rates; the model
checks it anyway: per F910 node, (R_max × a) / 3 = 6 GB/s of stripe
writes plus the share of reads it forwards, well under 25 GB/s.

### 2. Impact level as a share

The Job Engine's impact levels (LOW, MEDIUM, HIGH, OFF_HOURS) are
modelled as the share φ of the bottleneck the job may take: LOW 0.1,
MEDIUM 0.3, HIGH 0.6 (assumed; OneFS controls impact through worker
counts and throttling, and Dell publishes no fraction). The job's rate
is φ × R_max:

| Level | φ | Rate | 90 TB takes |
|---|---|---|---|
| LOW | 0.1 | 1.2 GB/s | 20.8 h |
| MEDIUM | 0.3 | 3.6 GB/s | 6.94 h |
| HIGH | 0.6 | 7.2 GB/s | 3.47 h |

### 3. Client latency

Clients reading the directory being moved load the same bottleneck with
utilisation ρ_c. Treat each node's bottleneck as an M/M/1 server with
mean service time S per read (S = 0.5 ms, assumed), shared by clients
and job. Mean response is S / (1 − ρ_c − φ), and for M/M/1 the response
time is exponential, so the 99th percentile is

p99 = ln(100) × S / (1 − ρ_c − φ) ≈ 4.61 S / (1 − ρ_c − φ).

The target p99 ≤ L gives the largest share the job may take:

φ_max(ρ_c) = 1 − ρ_c − ln(100) × S / L.

With S = 0.5 ms and L = 5 ms, ln(100) × S / L = 0.461:

| Client load ρ_c | φ_max | Highest level that fits | p99 at that level |
|---|---|---|---|
| 0.10 (night) | 0.439 | MEDIUM (0.3) | 3.84 ms |
| 0.30 (shoulder) | 0.239 | LOW (0.1) | 3.84 ms |
| 0.45 (working day) | 0.089 | none (pause) | 4.19 ms with no job |

Checks: HIGH at night gives p99 = 4.61 × 0.5 / 0.3 = 7.68 ms (over);
LOW by day gives 4.61 × 0.5 / 0.45 = 5.12 ms (over).

### 4. The scheduler

A greedy hourly rule: at each hour h, run the highest level with
φ ≤ φ_max(ρ_c(h)), else pause. Because the job's progress is linear in
time at a fixed level and the latency rule is per hour, the greedy rule
is optimal for completion time here (each hour independently takes the
largest admissible share; no hour's choice constrains another's). The
proof belongs in the spec: completion time is the first T with
Σ_{h<T} φ(h) × R_max ≥ 90 TB, and the greedy φ(h) is pointwise maximal.

With an assumed client profile (0.10 from 22:00 to 06:00, 0.30 from
06:00 to 09:00 and 18:00 to 22:00, 0.45 from 09:00 to 18:00) and the job
starting at Dell's default 22:00, the greedy schedule runs MEDIUM all
night and finishes at about 04:56, 6.94 hours in. A LOW-only policy
around the clock takes 20.8 hours and breaks the day target; HIGH at
night finishes by 01:28 but at a 7.7 ms p99.

### 5. A drive fails mid-move

OneFS runs restripe jobs such as FlexProtect and SmartPools in one
exclusion set, and FlexProtect has higher priority (to confirm in
Dell's Job Engine white paper before relying on it). If an F910 drive
fails at 01:00, the move pauses with about 3 h × 3.6 GB/s ≈ 38.9 TB
moved; the rest waits until the rebuild ends. If that runs past 06:00,
the remaining 51 TB rolls to the next night (another 3.9 h). The model
treats a pause as φ = 0 for the rebuild's duration, so the scheduler's
answer becomes "two nights".

## Data model

- `MoveModel` (constants, each tagged `sourced`, `twin's` or
  `assumption`): `r_read_gbps`, `r_write_gbps`, `write_amp`,
  `service_ms`, `target_p99_ms`, `levels: dict[str, float]`,
  `client_profile: list[float]` (24 values).
- `MoveHour`: hour, client load, level, φ, TB moved this hour, TB moved
  so far, p99 ms.
- `MovePlan`: `hours: list[MoveHour]`, `finishes_at`, `total_h`,
  `breaks_target: bool`, `paused_hours`.
- New optional field on the `move` step: `movePlan` (summary only:
  level, hours, finish time), so the default trace stays readable.

## Implementation steps

1. Write `DellPowerScaleF910/spec_move_schedule.md`: the four model
   parts above with the write-amplification derivation, the p99 formula
   and its exponential-tail derivation, the greedy-optimality argument,
   and the exclusion-set assumption with its source to confirm.
2. `backend/app/move_plan.py` (pure): `rate`, `p99_ms`, `phi_max`,
   `plan(model, start_hour, tb)`, `plan_with_pause(...)`.
3. Tests: the three-level table, the four p99 checks (3.84, 3.84, 4.19,
   7.68, 5.12 ms), the greedy plan finishing at 6.94 h, monotonicity
   (more client load never shortens a plan; a higher target never
   lengthens it), and the pause case rolling to a second night.
4. Endpoint `/api/move-plan?start=22&target=5` and a "Move planner"
   panel beside the trace: the 24-hour strip coloured by level, the p99
   line against the target, and the finish marker.
5. Copy on every number: "estimate", with the assumed rates listed.

## Acceptance criteria

- `move_plan.py` reproduces every table value above to 0.01.
- The planner never schedules a level whose p99 exceeds the target, and
  the tests prove it on random profiles (seeded).
- The default `three-nodes` trace is unchanged apart from the optional
  summary field; its golden changes only by that field.
- Every assumed constant is named on the panel, and the copy says Dell
  publishes no impact fractions.

## Effort estimate with reasoning

XL, Deep reasoning (~400k to 700k tokens): the arithmetic is small, but
the model has to be argued carefully (what the bottleneck is, why
M/M/1 is a fair first cut and where it is not, the greedy-optimality
proof, the exclusion-set behaviour), sourced where Dell says anything,
and then checked against the twin's existing invariants. Expect several
passes on the spec before code.

## Risks

- M/M/1 understates tails under bursty AI reads; the spec should show
  how M/G/1 (Pollaczek–Khinchine) with a higher service-time variance
  moves φ_max, and keep the conclusion as a bracket.
- The assumed per-node rates set R_max; if real rates are double, the
  move takes half the night and the conclusion (MEDIUM by night) still
  holds, but the hours change. Present hours as a range.
- Inline data reduction (on by default, the twin notes) lowers physical
  writes and moves the bound toward the read side; out of scope here
  but named.
- Do not present impact fractions as Dell's.

## Status history

- 2026-12-12: Proposed (08:00 ET slot). Pool sizes, protection and the
  10 p.m. default from the F910 README on `add-ai-factory-twins`
  `5f368ec`; every rate, share, service time and client profile is this
  item's own assumption, and the table values are this item's own
  arithmetic.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
