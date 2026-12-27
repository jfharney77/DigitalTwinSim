# DCI-235 Where DellPowerScaleH710's 30-day and 180-day rules could come from: two read curves through the trace's own 400 and 12 reads a day agree up to day 30 and then disagree about thirteen-fold on what moving the file costs in waiting, about 3 hours for an exponential decay against about 41 hours over three years for a long tail, and the long tail never goes 180 days unread

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

DellPowerScaleH710 follows one 2 TB file from the flash pool to the H710
(hybrid) pool on day 31 and to the A310 (archive) pool on day 215, under
the twin's own file pool policy: `YOUNG_DAYS = 30` (newer files stay on
flash) and `COLD_DAYS = 180` (not read for this long goes to archive).
The engine says both thresholds are the twin's choice, and the timeline
gives reads per day only at a few steps (400 on day 0, 12 on day 30, 0 by
day 214, 60 at a recall on day 400, 4 after it).

This item makes the thresholds a consequence of a read curve, and shows
that the curve's shape, not the thresholds, decides the outcome. Both
curves below pass through the trace's two early points:

- **Exponential:** `r(t) = 400·e^(−t/τ)` with τ = 30 / ln(400/12) =
  8.56 days.
- **Long tail (hyperbolic):** `r(t) = 400 / (1 + t/t0)` with t0 =
  30 / (400/12 − 1) = 0.93 days.

A full read of the 2 TB file at the trace's pool ceilings takes 55.6 s on
flash (36,000 MB/s), 166.7 s on H710 (12,000 MB/s) and 250 s on A310
(8,000 MB/s), so every read after a move costs 111.1 s more on H710 and
194.4 s more on A310. The extra waiting a move adds is the remaining
reads times that difference (exponential to infinity; the long tail over a
three-year horizon, since its integral diverges):

| Move day | Exponential: reads left | Extra wait on H710 | Long tail: reads/day then | Reads left to year 3 | Extra wait on H710 | On A310 |
|---|---|---|---|---|---|---|
| 30 (the twin's rule) | 103 | 3.2 h | 12.0 | 1,324 | 40.9 h | 71.5 h |
| 45 | 18 | 0.55 h | — | — | — | — |
| 180 | ≈ 0 | ≈ 0 | 2.05 | 669 | 20.6 h | 36.1 h |
| 214 | ≈ 0 | ≈ 0 | 1.73 | 605 | 18.7 h | 32.6 h |

Under the exponential curve the file is read less than once a day from
day 51 and less than once a month from day 80, so the 180-day archive
rule is late by about 100 days and costs nothing to bring forward. Under
the long tail the file is still read about 1.7 times a day on day 214,
the chance of 180 days with no read is effectively zero, and the
`policy-a` step never happens; the trace's own day-400 recall (60 reads a
day) is evidence that this file's reads have a tail.

The page's lesson: **a file pool policy is a bet on the read curve.**
Thresholds look like settings, but whether a move saves anything depends
on a curve the administrator usually has not measured, and two curves
that agree for a month can differ thirteen-fold afterwards.

## Motivation

- It explains the two numbers the trace hard-codes, which the engine
  itself calls the twin's choice, and it does so with figures already in
  the twin (the timeline and the three read ceilings).
- It adds the cost side the H710 twin lacks: the trace shows the move and
  the slower ceiling, but not how often the slower ceiling is paid.
- It is distinct from DCI-047 (the twin itself, Implemented), DCI-006 (the
  F910 twin) and DCI-189 (Approved, PowerScale for Azure's incremental
  schedule): none of them prices a tier move by reads.

## Current state

On `add-ai-factory-twins` (`5f368ec`; John's `15ddf9c5` changed only this
twin's `styles.css`):

- `DellPowerScaleH710/backend/app/engine.py`: `YOUNG_DAYS = 30`,
  `COLD_DAYS = 180`, `POLICY`, `target_pool(age_days,
  days_since_access)`, and `_TIMELINE` with the reads per day listed
  above. Read ceilings 36,000, 12,000 and 8,000 MB/s by pool, each with
  its bound (cpu, disk, cpu).
- `frontend/src/components/CeilingSweep.tsx`: a sweep of the read
  ceiling; no time axis and no read curve.

## Proposed design

- `backend/app/curve.py` (pure): `fit_exponential(points)`,
  `fit_hyperbolic(points)` (both exact through two points, least squares
  for more), `reads_between(curve, a, b)`, `extra_wait_hours(curve,
  move_day, from_pool, to_pool, size_mb, horizon_days)`,
  `p_no_read(curve, start_day, gap_days)` (Poisson: `exp(−∫ r dt)`), and
  `cold_day(curve, threshold_per_day)`.
- `GET /api/policy?curve=exponential|longtail&young=&cold=` returning the
  table above for any pair of thresholds; the default trace is unchanged.
- A "Policy as a bet" panel beside `CeilingSweep`: the two curves on a log
  axis through the trace's points, the move days as vertical lines, the
  shaded area between the curve and zero after each move labelled with
  its hours of extra waiting.
- Copy that keeps the two curves as illustrations fitted to the twin's
  own illustrative timeline, not measurements.

## Implementation steps

1. Write `curve.py` with tests pinning τ = 8.56 d, t0 = 0.928 d, 3.2 h and
   40.9 h for the day-30 move, and `p_no_read(longtail, 34, 180) < 1e-50`.
2. Add the endpoint and a golden for it; assert `/api/namespace` is
   byte-identical.
3. Draw the panel and add a use case ("Should archive be 180 days or 90?")
   with leveled copy.
4. Read Dell's SmartPools white paper again for which access-time
   attributes policies can use and how often the job runs; record it in
   `sources.json` and the copy.

## Acceptance criteria

- Both fits pass exactly through (0, 400) and (30, 12).
- The exponential fit's `cold_day(·, 1)` is day 51 and `cold_day(·, 1/30)`
  day 80, to the day.
- For any thresholds, the long-tail extra wait is greater than or equal to
  the exponential one after day 30.
- `/api/namespace` unchanged.

## Effort estimate with reasoning

M (about 4 to 5 hours): two closed-form fits and integrals with exact
tests, one endpoint, one chart panel and a use case.

## Risks

- A full-file read at the pool's ceiling is a lower bound on time and
  ignores partial reads and caching; the page must say the waits are for
  whole-file reads at pool ceilings.
- Fitting through two illustrative points proves nothing about real
  workloads; the panel's point is the disagreement, not either number.
- Keep the policy engine's rules as they are; this item explains them, it
  does not change `target_pool`.

## Status history

- 2026-12-12: Proposed (00:00 ET slot). `engine.py` (`YOUNG_DAYS`,
  `COLD_DAYS`, `_TIMELINE`, the pool ceilings) and `README.md` read on
  `add-ai-factory-twins` `5f368ec`; the table is computed from those
  figures with the two fitted curves, which are illustrations.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
