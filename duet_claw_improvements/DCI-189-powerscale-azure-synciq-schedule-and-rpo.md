# DCI-189 How often SyncIQ can run in DellPowerScaleAzure: worst-case data loss as interval plus job time (about 25 hours nightly, 68 minutes hourly, 21 minutes every quarter hour), a fixed per-job cost that sets the floor near 5 minutes long before the 8 Gb/s link does, and a 1 TB burst that one 15-minute job cannot finish

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

DellPowerScaleAzure replicates a 108 TB directory to OneFS on Azure over a
10 Gb/s circuit of which replication gets 8 Gb/s, with 2 % daily change
(2.16 TB) sent as one nightly incremental of 36 minutes. Its catalog text
already says the target "trails by up to one interval, which is the RPO".
That is the start of the story but not the number: the copy is only
current once the job that started at the end of the interval has
finished, so worst-case loss is interval plus job time, and job time has a
part that does not shrink with the interval. This item adds the schedule
as a choice and computes what each choice costs.

## Model

- Link L = 8 Gb/s = 3.6 TB/h (the engine's `EFFECTIVE_GBPS`).
- Change arrives unevenly: 80 % of the daily 2.16 TB inside 10 business
  hours (estimate), so the peak rate r = 0.1728 TB/h and link utilisation
  ρ = r / L = 0.048.
- A job has a fixed cost s (snapshot, comparing against the previous
  snapshot, setting up workers), illustrative 5 minutes, plus the changed
  data over the link.
- With interval T: job time d(T) = s + r·T / L; worst-case loss
  RPO(T) = T + d(T) (a write just after the snapshot waits a whole
  interval for the next snapshot, then that job's run).
- Jobs keep up only if d(T) ≤ T, i.e. T ≥ s / (1 − ρ) = **5.25 min**. The
  link is 5 % busy at peak; the fixed cost, not the bandwidth, sets the
  shortest schedule.

| Interval | Job time | Worst-case loss |
|---|---|---|
| 5.5 min | 5.3 min | 10.8 min |
| 15 min | 5.7 min | **20.7 min** |
| 1 h | 7.9 min | **67.9 min** |
| 4 h | 16.5 min | 256.5 min |
| nightly (24 h, whole day's change) | 41.0 min | **1,481 min, about 24.7 h** |

The nightly job time, 36 minutes of transfer plus the 5-minute fixed cost,
matches the engine's own `INCREMENTAL_MINUTES = 36`.

**Bursts.** A 1 TB drop (a new training set copied in at 10:00) takes
16.7 minutes on the link. On a 15-minute schedule that one job overruns,
the next start is skipped or queued, and the backlog clears in B / (L − r)
= **17.5 minutes**; the worst loss during the burst is about 15 + 5 + 16.7
= 36.7 minutes. On an hourly schedule the same burst is invisible apart
from one 24-minute job.

## Motivation

- "RPO = interval" understates loss by the job time, and the twin has the
  numbers to say by how much.
- The reader's next question after "the first sync takes 30 hours" is "and
  after that, how current is the copy?". The answer is a schedule, and it
  is cheap: the link is nearly idle.
- It shows where the floor comes from, a fixed per-job cost, which is the
  same shape as DCI-185's compaction trade-off.

## Current state

- `DellPowerScaleAzure/backend/app/engine.py`: `DATASET_TB = 108`,
  `DAILY_CHANGE_PERCENT = 2`, `LINK_GBPS = 10`, `EFFECTIVE_GBPS = 8`,
  `transfer_minutes`, `FULL_SYNC_MINUTES = 1800`, `INCREMENTAL_MINUTES = 36`;
  phases `replicate`, `incremental`, `steady`.
- `DellPowerScaleAzure/backend/app/catalog.py`: SyncIQ option text
  ("the target trails by up to one interval, which is the RPO").
- `DellPowerScaleAzure/frontend/src/components/ExtendCounters.tsx` and
  `HybridView.tsx`: counters and map.

## Proposed design

1. `backend/app/schedule.py` (pure): `ChangeProfile(daily_tb,
   business_share, business_hours)`, `job_minutes(interval_min, profile,
   link_gbps, fixed_min)`, `worst_loss_minutes(...)`,
   `min_interval_minutes(...)`, `burst(interval_min, burst_tb, ...)`
   returning overrun count, drain minutes and worst loss.
2. `Arithmetic` gains `schedule_rows` (the five rows above) for the
   counters panel; the default trace is unchanged.
3. Copy change in `catalog.py`: "the target trails by up to one interval
   plus one job's run".
4. A schedule chip set (nightly, 4 h, 1 h, 15 min) in `ExtendControls`
   that redraws the table and highlights the chosen row; a burst toggle.

## Implementation steps

1. Read Dell's SyncIQ documentation for schedule options (including any
   run-when-source-modified mode and minimum interval) and for what a job
   does before it sends data; cite it, and replace the 5-minute fixed cost
   with a sourced range if one exists, else keep it labelled illustrative.
2. Write `schedule.py` with tests pinning the table, T_min = 5.25 min, the
   nightly 41-minute job against `INCREMENTAL_MINUTES + 5`, and the burst
   (drain 17.5 min, worst 36.7 min).
3. Add `schedule_rows` and the copy change; check golden digests only move
   for the added field.
4. Chips and highlight in the frontend.

## Acceptance criteria

- Table and burst figures reproduced from `schedule.py`, not typed.
- d(T) ≤ T for every offered interval, and the panel refuses an interval
  below `min_interval_minutes`.
- The SyncIQ copy no longer equates RPO with the interval.

## Effort estimate with reasoning

M (4 to 6 hours): closed-form arithmetic, one new pure module, a field and
a small control. The time goes on reading SyncIQ's schedule behaviour.

## Risks

- Change profiles vary widely; the 80 % / 10 h split and the 5-minute
  fixed cost are estimates and must be editable and labelled.
- SyncIQ's real behaviour on overrun (skip or queue) must be taken from
  Dell's documentation, not assumed.

## Status history

- 2026-12-10: Proposed (12:00 ET slot). Closed-form figures from the
  engine's own constants plus labelled estimates.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
