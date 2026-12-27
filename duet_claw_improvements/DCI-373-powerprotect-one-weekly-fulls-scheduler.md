# DCI-373 Spread DellPowerProtectOne's weekly fulls across the nights: one night of all 240 fulls takes about 8.5 hours on 16 streams, splitting the bytes evenly still leaves nights from 3.1 to 5.9 hours because one 2.76 TB share runs on one stream, and only splitting the big jobs brings every night to 2.4 to 2.7 hours, a floor set by the largest database (estimates, Deep reasoning)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-16

## Summary

The PowerProtect One twin's trace runs one first full (about nine
hours, illustrative) and then "steady nightly incrementals". It never
asks the question an administrator faces in week two: the policy also
wants periodic fulls, every asset's full takes far longer than its
incremental, and they all have to fit in the backup window under the
storage unit's stream limit. Put every full on Sunday and Sunday
overruns. Spread them evenly by bytes and the busiest night is still
twice as long as the average, because the time a night takes is not its
bytes divided by its streams: it is at least its single longest job.

This item adds a scheduler to the twin that assigns each asset's full to
a night of the week, decides which jobs to split into parallel slices,
and reports each night's expected length and the floor no schedule can
beat. Every number below comes from a scratch prototype on an
illustrative estate shaped like the twin's (180 VMs, 40 databases, 20 NAS
shares); none is Dell's.

## The model

### Estate (illustrative, seeded)

Each asset *i* has kind *k*, size *s_i* (GB, lognormal) and daily change
fraction *c_k*:

| Kind | Count | Mean size | CV | Daily change |
|---|---|---|---|---|
| VM | 180 | 100 GB | 0.8 | 3 % |
| Database | 40 | 500 GB | 0.6 | 5 % |
| NAS share | 20 | 1,500 GB | 0.7 | 1 % |

Seed 371 gives 63.8 TB in all; the largest jobs are NAS shares of 2,759,
2,332 and 1,894 GB and a 1,242 GB database. Nightly incrementals total
1.84 TB.

### Throughput

The storage unit admits at most *S* concurrent streams (DD Boost stream
limits are per model and per unit; the twin uses *S* = 16, illustrative)
and one job uses one stream at *r* GB/h (130 MB/s, about 468 GB/h,
illustrative). These were chosen so the first full is about the trace's
nine hours: 63.8 TB / (16 × 468 GB/h) = **8.5 h** ideal and 8.55 h with
LPT packing.

### One night

A night *n* runs the fulls assigned to it plus everyone else's
incremental. Its jobs are *p_j = g_j / r* hours. With *S* identical
streams and no preemption, the night's length is the makespan of
*P || C_max*. Two lower bounds hold for any schedule:

- **Work bound:** *L_work = Σ p_j / S*.
- **Longest-job bound:** *L_job = max p_j*.

So *C_max ≥ max(L_work, L_job)*. Longest Processing Time first is within
*(4/3 − 1/(3S))* of optimal (Graham, 1969), which for *S* = 16 is
1.313; in the prototype's runs LPT's busiest night came within 0.04 h
of the larger lower bound, so it is optimal or nearly so here.

### The week

Assign fulls to nights *x_{i,n} ∈ {0,1}* with *Σ_n x_{i,n} = 1*;
minimise *max_n C_max(n)*. This is a two-level makespan problem
(bin-of-machines). The week-level lower bound is

*L_week = max( (Σ s_i / 7 + Σ c_k s_i) / (S r), max_i s_i / r )*.

With the seed: work part 1.46 h, longest-job part **5.89 h**. The longest
NAS share alone sets the week's busiest night, whatever the schedule.

### Splitting

If an agent can split a job into *m* slices that run in parallel
(file-system shares can be walked in parallel; whether a given agent
does, and how, must be checked against Dell's documentation before the
twin claims it), *p_j* becomes *m* jobs of *p_j / m*. The twin's
splitting rule is a slice size *σ*; at *σ* = 200 GB the NAS shares
become slices of under half an hour and the longest unsplittable job is
the 1,242 GB database, **2.65 h**, the new floor.

## Results (prototype, seed 371, estimates)

| Schedule | Busiest night | Quietest night | Floor |
|---|---|---|---|
| All fulls one night | 8.55 h | 0.25 h (incrementals) | 8.5 h |
| Even by bytes (9.1 TB each), no splitting | 5.89 h | 3.11 h | 5.89 h |
| Hour-aware greedy, no splitting | 5.89 h | 3.68 h | 5.89 h |
| Even by bytes, NAS split at 200 GB | 2.65 h | 1.93 h | 2.65 h |
| Hour-aware greedy, NAS split at 200 GB | 2.65 h | 2.35 h | 2.65 h |

Readings:

1. **Balancing bytes is not balancing hours.** Seven nights of 9.1 TB
   each run from 3.1 to 5.9 hours.
2. **No placement beats the longest job.** Without splitting, the hour-
   aware schedule only lifts the quiet nights; the busiest stays at the
   5.89 h floor.
3. **Splitting moves the floor to the next unsplittable job** (the
   largest database), and then the hour-aware schedule holds every night
   within 0.3 h of that floor.
4. **Incrementals barely matter.** At 1.84 TB they are 0.25 h on 16
   streams; with each asset's change rate varied by a lognormal factor
   (CV 0.5) no night overran a 2.75 h window in 600 trials. The
   chance-constrained version is built but is not the headline.

## Data model

```python
@dataclass(frozen=True)
class Asset:
    id: str
    kind: Literal["vm", "db", "nas"]
    size_gb: float
    change_per_day: float        # fraction
    splittable: bool             # True only where the twin cites support

@dataclass(frozen=True)
class StreamBudget:
    streams: int                 # S, illustrative
    gb_per_hour: float           # r, illustrative
    window_h: float              # the policy's window

@dataclass(frozen=True)
class NightPlan:
    night: int                   # 0 = Sunday
    fulls: tuple[str, ...]
    jobs_h: tuple[float, ...]    # after splitting
    makespan_h: float            # LPT
    work_bound_h: float
    job_bound_h: float
    binding: Literal["work", "longest-job"]
    limiter: str                 # the asset id that sets job_bound_h

@dataclass(frozen=True)
class WeekPlan:
    nights: tuple[NightPlan, ...]
    floor_h: float               # L_week
    gap_h: float                 # busiest makespan − floor
    p_overrun: tuple[float, ...] # per night, seeded Monte Carlo
```

## Algorithm

1. Expand assets into jobs (splitting where `splittable` and size above
   *σ*).
2. Sort fulls by duration, descending. For each, place it on the night
   whose LPT makespan after adding it is smallest (ties: fewest fulls),
   recomputing that night's LPT exactly (240 jobs, 7 nights: trivial).
3. Local search: try every pairwise swap of fulls between the busiest
   night and each other night; accept if the busiest makespan falls;
   stop when no swap helps or the busiest equals `floor_h`.
4. Report each night's binding bound and limiter, so the UI can say
   "this night is long because of share nas-07, not because of bytes".
5. Optional: seeded Monte Carlo over change rates for `p_overrun`.

Complexity: *O(F · N · J log J)* for the greedy (*F* fulls, *N* = 7,
*J* ≈ 260 jobs), well under a second in Python.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`):

- `DellPowerProtectOne/backend/app/engine.py`: `ASSETS = 240` (180 VMs,
  40 databases, 20 NAS shares), a first full of about nine hours at the
  `protect` step (`elapsed_minutes` 596, the longest dwell), steady
  nightly incrementals; prose mentions stream limits on the storage unit
  but no number. No per-asset sizes, no streams, no week.
- DCI-179 (this twin's update window) and DCI-278 (verify speed on a disk
  store) touch windows and backup speed but neither schedules jobs.
- `PhysicsDataDomain/` does dedupe arithmetic; nothing in the repo
  schedules backup jobs. `TWIN_IMPROVEMENTS.md` has no such entry.

## Proposed design

- `backend/app/week.py` (pure) with the model and algorithm above;
  `GET /api/week?streams=&gbPerHour=&slice=&seed=` returns `WeekPlan`.
- A "Week" panel on the policy page: seven bars, each split into its
  work and its longest job, with the floor as a line across all seven and
  the limiter named; toggles for "split large jobs" and the schedule
  (one night, by bytes, by hours).
- The trace stays as it is; the week is a lab beside it.

## Implementation steps

1. Check Dell's documentation for stream limits by Data Domain model and
   for how Data Manager protects large NAS shares and databases (whether
   and how a job is split); set `splittable` only where cited.
2. `week.py` with tests pinning the table (seed 371): 63.8 TB, 8.55 h,
   5.89 h floor unsplit, 2.65 h floor split, nights 2.35 to 2.65 h.
3. An independent checker in `tools/` (brute-force LPT plus an exact
   ILP on a small estate) that agrees with `week.py`.
4. Week panel; README section with the bounds and their sources.

## Acceptance criteria

- Every night's makespan is at least both of its lower bounds, and LPT is
  within the Graham factor of the exact optimum on small estates.
- The table's numbers reproduce from the seed.
- The UI names the limiter for each night and labels all sizes and rates
  as illustrative.
- Splitting is offered only for kinds with a cited source.

## Effort estimate

XL, **Deep reasoning** (~400k to 700k tokens): the scheduling theory is
standard but the honest version needs sourcing Dell's stream limits and
splitting behaviour, an exact solver to check the heuristic, and careful
copy that separates the twin's estate from any customer's.

## Risks

- Stream limits and per-stream throughput vary widely by model and
  network; the shape (longest job sets the floor) is robust, the hours
  are not.
- Real policies often use synthetic or forever-incremental fulls, which
  make the weekly full nearly as cheap as an incremental for VMs. The
  twin should show that case too (it removes most VM fulls from the
  problem and leaves the big unsplittable jobs as the whole story).
- Splitting rules are product-specific; claiming support that Dell does
  not document would be wrong, hence the cited flag.

## Status history

- 2026-12-16: Proposed (catalog run, 16:00 ET slot, started from the
  channel). All figures from a scratch prototype (seed 371) on an
  illustrative estate; the twin's own engine has no sizes or streams.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
