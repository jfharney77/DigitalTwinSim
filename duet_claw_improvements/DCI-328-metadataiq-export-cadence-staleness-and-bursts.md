# DCI-328 How often DellPowerScaleMetadataIQ should export, worked out: the fixed cycle cost, not the changes, sets the floor (a 10 % job budget gives about 30 minutes, Dell's example), aligned schedules cut a fleet-wide answer's mean age from about 25.5 to 18.1 minutes while staggering them makes it 28.1, and one recursive permission change on Amsterdam's 420 M entries leaves the index 173 minutes old and the twin's "changes behind the index" about 486 times too low (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~300k to 500k tokens)
- **Added:** 2026-12-15

## Summary

DellPowerScaleMetadataIQ runs one schedule, "every day every 30
minutes", takes Dell's example interval as given, and computes
`changes_not_in_index = change rate × index age`. Three questions sit
under that line and the twin answers none of them:

1. **What interval should a site pick?** Shorter is fresher, but each
   cycle costs the cluster a snapshot, a ChangelistCreate job and the
   transfer.
2. **How should three clusters' schedules line up** when one question
   spans all three?
3. **What happens when changes arrive in a burst** (a recursive `chmod`,
   a project copied in, a scratch directory deleted), so a cycle runs
   longer than the interval?

This item derives all three from the twin's own constants, adds the
missing physics (overwrites coalesce in a changelist; a busy job skips
its next tick), and turns the answers into a scenario and a planner.

## Motivation

- The age the twin shows (4 to 34 minutes) is the whole cost of the
  design; the interval is the only knob a customer turns, and the twin
  cannot say what turning it does.
- `changes × age` is wrong in both directions: it overcounts repeated
  edits to the same file and badly undercounts a bulk change. A twin that
  teaches "the index is never current" should count what is actually
  missing.
- The fleet question (three clusters, one answer) is MetadataIQ's selling
  point ("global metadata catalog") and has a non-obvious answer.
- It complements DCI-245 (index host sizing, Approved), which sizes the
  host, not the schedule.

## Current state

On `add-ai-factory-twins` (`5f368ec`), `DellPowerScaleMetadataIQ/backend/app/engine.py`:

- `CLUSTERS`: Amsterdam (400 M files, 20 M dirs, 5 k changes/min),
  Austin (250 M, 10 M, 8 k/min), Singapore (900 M, 30 M, 2 k/min).
- `EXPORT_RATE_K_PER_MIN = 3_000`, `CYCLE_OVERHEAD_MINUTES = 3`,
  `BATCH_ENTRIES = 2_048`, `SCHEDULE_MINUTES = 30`,
  `NET_NEW_NUM / NET_NEW_DEN = 1 / 5`.
- `changes_k(c, minutes) = rate × minutes` (linear, no coalescing);
  `cycle_minutes(span) = 3 + max_c ceil(changes / 3,000)`;
  `next_tick(t)` assumes the schedule always fires; `index_age(now,
  snapshot_at)`; `changes_not_in_index_k = rate × age`.
- The three clusters "are drawn cycling together so the trace can be
  read; in reality each runs its own schedule" (module docstring).
- No other item, `TWIN_IMPROVEMENTS.md` entry or `future_enhancements`
  spec touches MetadataIQ's schedule: `future_enhancements/52` lists the
  twin only as a candidate for the shared chart components.

## Proposed design

### 1. Unique changes per cycle (coalescing)

A changelist holds entries that differ between two snapshots, not change
events. Split each cluster's change stream into a hot set of `H`
entries receiving a share `h` of the `R` changes per minute, and a cold
remainder where repeats in one interval are negligible:

    U(T) = H · (1 − exp(−h R T / H)) + (1 − h) · R · T

(Each hot entry is changed as a Poisson process at rate `h R / H`; the
probability it changed at least once in `T` is `1 − e^{−hRT/H}`.)
`U(T) ≤ R T` always, with equality as `H → ∞`. Estimates for the three
clusters (labelled): Amsterdam `h = 0.6`, `H = 500 k` (documents and
mailboxes saved over and over); Austin `h = 0.5`, `H = 2 M` (render
scratch); Singapore `h = 0.3`, `H = 50 k` (index files of the archive).

Unique / raw at the twin's rates:

| T (min) | Amsterdam | Austin | Singapore |
|---|---|---|---|
| 30 | 0.949 | 0.985 | 0.952 |
| 240 | 0.718 | 0.897 | 0.798 |
| 1,440 | 0.469 | 0.664 | 0.717 |

So at Dell's 30 minutes coalescing barely matters (5 %); for a daily
schedule it halves Amsterdam's changelist.

### 2. Cycle time, age, and the job budget

`D(P) = c₀ + U(P) / X` with `c₀ = 3` min and `X = 3,000 k` entries/min.
While `D(P) ≤ P` the index reflects the snapshot taken at the last tick
whose transfer finished; at a uniformly random query time the age is
uniform on `[D, D + P]`, so

    mean age = D + P / 2,   worst age = D + P.

The share of time the cluster runs the export job is `D(P) / P`. For a
budget `β`:

    D(P) / P ≤ β  ⇔  P ≥ c₀ / (β − u),   u = U(P) / (P X) ≈ R / X

With `R / X ≤ 8 / 3,000 = 0.0027`, the change stream is negligible and
**`P_min ≈ c₀ / β`**: the fixed cost sets the floor.

| P (min) | D (min) | Mean age | Worst age | Job share |
|---|---|---|---|---|
| 5 | 3.01 | 5.5 | 8.0 | 60 % |
| 15 | 3.02–3.04 | 10.5 | 18.0 | 20 % |
| 30 | 3.02–3.08 | 18.0–18.1 | 33.0–33.1 | 10.1–10.3 % |
| 60 | 3.04–3.16 | 33.0–33.2 | 63.0–63.2 | 5.1–5.3 % |
| 120 | 3.07–3.30 | 63.1–63.3 | 123.1–123.3 | 2.6–2.8 % |

Budget solutions (smallest P): β = 5 % → 60.7–63.3 min; β = 10 % →
30.2–30.8 min; β = 20 % → 15.0–15.2 min. Dell's 30-minute example is
the 10 % line.

With a weight `w` (minutes of mean age the site would trade for the
whole job share), minimise `J(P) = D + P/2 + w c₀ / P`:
`P* = √(2 w c₀)`. Dell's 30 minutes corresponds to `w = 150`; `w = 50`
gives 17.3 minutes, `w = 450` gives 52.0.

### 3. Three clusters, one answer

A fleet-wide question's answer is as old as its oldest part:
`A_fleet = max_c A_c`. With every cluster at `P = 30`, by Monte Carlo
(200,000 query times, seed 7) and in closed form for the aligned case:

| Schedules | Mean fleet age | Worst |
|---|---|---|
| Aligned (all tick together) | 18.1 min | 33.1 min |
| Independent (random phases) | 25.5 min | 33.1 min |
| Staggered by P/3 (to spread host load) | 28.1 min | 33.1 min |

For independent phases, `E[max of n uniforms on [0,P]] = nP/(n+1)`, so
three clusters give `D + 3P/4` instead of `D + P/2`. Staggering, the
natural move to spread load on the index host, is the worst choice for
the fleet question. Aligning costs host load: the three changelists
arrive together, `Σ U_c(30) ≈ 435 k` documents, about 0.29 min at an
assumed 1,500 k documents/min ingest (estimate), so here alignment is
free. The planner reports the ratio `Σ U_c / (I · P)` and recommends
aligning while it is under 0.1.

### 4. Bursts and skipped ticks

Assume a OneFS job of a given type does not start while the previous one
runs, so a tick that fires during a cycle is skipped and the next cycle
starts at the first tick after it finishes (to be confirmed in step 1;
if ticks queue instead, the model changes one line). Then the effective
period after a long cycle is `P · ceil(D / P)`, and the system is stable
iff the long-run unique change rate is below `X`, which here it is by a
factor of more than 300.

Scenario `bulk-acl`: a recursive permission change touches all 420 M
Amsterdam entries in the interval after the 0-minute snapshot (estimate
of a realistic admin action). The 30-minute cycle's changelist is
`420 M + U(30)`, so `D = 3 + 420,142 / 3,000 = 143.0` min; it lands at
173.0 min; ticks at 60 to 150 are skipped; the next cycle runs at 180
over a 150-minute span in 3.2 min. Until 173 the index shows the
pre-burst snapshot: **worst age 173 minutes**, and the entries missing
from it are about 420.7 M, where the twin's formula
(`5 k/min × 173 min`) says 0.87 M, about 486 times too few.

### Engine changes (all additive; today's trace byte for byte by default)

`DellPowerScaleMetadataIQ/backend/app/cadence.py`, pure:
`unique_changes_k(c, minutes)`, `cycle_minutes_u(c, span)`,
`age_stats(c, period)`, `min_period(c, beta)`, `best_period(c, w)`,
`fleet_age(period, phases)` (closed form for aligned and independent,
exact piecewise integral for given phases), `run_schedule(c, period,
bursts)` returning cycle start/finish times with skipped ticks.

- `Cluster` gains optional `hot_share` and `hot_entries_k` (default
  `None` = today's linear model).
- `IndexState` gains optional `unique_changes_not_in_index_k` beside the
  existing field, and `skipped_ticks`.
- Scenario `bulk-acl` and a `GET /api/cadence?period=&beta=&w=` planner.
- Frontend: a small "cadence" panel with the age band (D to D + P) and
  job share for a period slider, and an aligned / independent / staggered
  toggle that shows the fleet max-age.

## Implementation steps

1. Read Dell's MetadataIQ white paper and the OneFS Job Engine
   documentation for what happens to a scheduled job whose previous run
   is still going (skip, queue, or run late), and for the snapshot and
   ChangelistCreate costs; update `c₀` and step 4 if they say otherwise.
2. Write `tools/metadataiq_cadence_tables.py` that reproduces every
   table above from the twin's constants and the labelled estimates
   (seeded Monte Carlo plus the closed forms).
3. Write `cadence.py` with property tests: `U(T) ≤ R T`, concave,
   `U(T) → R T` as `H → ∞`; mean age equals `D + P/2` against brute-force
   simulation within 0.1 min; aligned ≤ independent ≤ staggered for
   equal periods; the budget solution satisfies `D/P ≤ β` and is minimal
   to 0.1 min; `run_schedule` never overlaps two cycles of one cluster.
4. Add the optional fields, `bulk-acl`, the endpoint, a golden for the
   new scenario and a digest note; confirm the default trace is unchanged.
5. Build the cadence panel and a tour beat; update the README's
   "never current" section with the corrected count.

## Acceptance criteria

- With the new fields unset, `simulate()` is byte-identical to today's.
- The five tables regenerate from the tool within the stated rounding.
- `bulk-acl` shows `skippedTicks = 4` (60, 90, 120, 150), a worst age of
  173 min and `uniqueChangesNotInIndexK ≈ 420,669` at the last step
  before the burst cycle lands.
- The planner's `min_period(beta=0.10)` lies between 30 and 31 minutes
  for all three clusters.
- Every estimate (hot shares and sizes, ingest rate, the skip rule until
  confirmed) is in one table with a source or "estimate".

## Effort estimate

XL, about 3 to 4 days, and token-heavy: the derivations (coalescing,
age distributions, order statistics for the fleet, the skip dynamics)
each need checking against a brute-force simulator, and the Job Engine
behaviour needs reading in Dell's documentation before step 4. Expect
roughly 300k to 500k tokens across design, verification and the tables.

## Risks

- The hot-set split is a modelling choice; real change streams are
  closer to Zipf. The two-class form is chosen because it has a closed
  form and the tests bound it; a Zipf variant can replace it behind the
  same function.
- If OneFS queues missed ticks rather than skipping them, the burst
  story changes (back-to-back cycles, shorter recovery). Step 1 settles
  it before any code.
- Dell publishes no export throughput, so `X` and `c₀` stay the twin's
  illustrative values; the lesson (`P_min ≈ c₀ / β`) holds for any
  values where `R ≪ X`.

## Status history

- 2026-12-15: Proposed (catalog run, 04:00 ET slot). All tables computed
  with a scratch script from the twin's constants on
  `add-ai-factory-twins` (`5f368ec`) and the labelled estimates; the
  fleet figures are a seeded Monte Carlo (200,000 samples, seed 7)
  checked against `D + nP/(n+1)` for independent phases.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
