# DCI-368 The odds behind DellPowerEdgeT160's scripted year: with faults landing at any hour of the week, a next-business-day part takes 49 hours on average (93 % of faults wait longer than the twin's 23), the mirrored build expects about 0.85 hours of outage a year but faces a 7.5 % chance of a day-long outage over five years, and the mirror's real risk is an unreadable sector during the rebuild (27 % for a 4 TB desktop-class drive by its spec rate) rather than a second drive failing (about 1 in 10,000) (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-16

## Summary

The T160 twin teaches single points of failure with one scripted year: the
supply fails on day 200 and a part arrives 23 hours later, a drive fails
on day 290 and the mirror carries it. Every number is honest about being
illustrative, but the build table then compares six builds on that one
year, so "a spare supply on the shelf saves 23 hours" is a statement about
one afternoon, not about the builds.

This item adds the model the comparison needs: failure rates per part,
the time of week a fault lands, what each service level does with that
time, and what a mirror actually protects against during its rebuild. It
keeps the scripted year as the story and puts expected hours, tail odds
and the mirror's exposure beside it.

## Findings (scratch prototype; every rate and time an estimate unless noted)

### 1. When the part arrives depends on when the fault lands

Assume a fault is equally likely at any minute of the week, a call logged
before 17:00 on a weekday is that day's request (after 17:00 the next
weekday's; Saturday and Sunday count as Monday's), and the part arrives at
13:00 on the next business day after the request day. Integrating over the
10,080 minutes of a week:

- mean wait **49.2 h**, median 41.0 h, minimum 20.0 h (Monday 17:00 or
  just before), maximum **92.0 h** (Friday 17:01 to Tuesday 13:00);
- **93 %** of faults wait longer than the twin's 23 h; 40 % wait more than
  48 h.

For "someone on site" policies (a spare on the shelf, a second server),
the wait is until someone is there (weekdays 08:00 to 17:00): mean 14.5 h,
and 24 % of faults still mean more than a day of outage, all of them on
evenings and weekends.

### 2. Expected outage per year

Rates (estimates, per year): supply 1.0 %, processor 0.1 %, system board
0.5 % (the board is a single point the twin's list omits), each drive
1.5 %. The closet's 300 hours a year at 38 °C instead of 22 °C raise the
supply's rate by the Arrhenius rule of thumb (×2 per 10 °C, so ×3.03 for
those hours): ×1.07 over the year. Repair: the wait above plus 1 h to fit a
supply, 2 h for a board, 0.5 h to change a cabled drive (a shutdown, so
planned), 6 h to restore a lone drive from backup (the twin's constants).

| Build | Expected unplanned h/yr | P(an outage over 24 h) in 1 yr | in 5 yr |
|---|---|---|---|
| Mirror, next business day (as traced) | 0.85 | 1.55 % | 7.5 % |
| One drive, next business day | 1.68 | 3.0 % | 14.3 % |
| Mirror, spare supply on the shelf | 0.48 | 0.82 % | 4.0 % |
| Mirror, four-hour on-site | 0.09 | 0 | 0 |
| Two T160s, one standing by | 0.29 | 0.41 % (evening and weekend faults only) | 2.0 % |

Expected hours are tiny for every build; that is exactly why they are the
wrong headline for a branch office. The question an owner asks is "what
are the odds we lose a whole working day?", and there the builds differ by
a factor of about two between the shelf spare and the traced build, and
the four-hour contract removes the tail entirely because it is the only
policy that covers nights and weekends.

### 3. What the mirror protects against

After one drive fails, the mirror is exposed from the failure until the
rebuild ends: wait for a drive (49.2 h mean) + 0.5 h swap + 6 h rebuild =
55.7 h.

- **Second drive failure in that window:** 1 − exp(−0.015 × 55.7 / 8,760)
  ≈ **9.5 × 10⁻⁵** per first failure, about 3 × 10⁻⁶ per year.
- **Unreadable sector while the rebuild reads the survivor end to end:**
  P = 1 − exp(−bits × rate). At the spec rates drives are sold with:

| Drive | 1 in 10¹⁴ bits (desktop class) | 1 in 10¹⁵ (enterprise class) |
|---|---|---|
| 2 TB | 14.8 % | 1.6 % |
| 4 TB | 27.4 % | 3.1 % |
| 8 TB | 47.3 % | 6.2 % |

Spec rates are upper bounds and field rates are usually far lower, so the
twin shows these as "by the drive's specification", but the ordering
holds by two to three orders of magnitude: the mirror's residual risk is a
damaged file found during the rebuild, not a lost array. With S160
software RAID the consequence is a block the rebuild cannot copy (one file
to restore from backup), which the twin should show as a small restore,
not an outage.

## Data model

```python
class PartRate(NamedTuple):
    part: str            # "power supply", "processor", "system board", "drive"
    afr: float           # failures per year at 22 °C, estimated
    arrhenius_q10: float # rate multiplier per 10 °C, default 2.0
    source: str

class ServicePolicy(NamedTuple):
    id: str              # "next-business-day", "four-hour", "spare-on-shelf", "second-server"
    covers: set[str]     # parts this policy speeds up (a shelf spare covers the supply only)
    wait_fn: str         # "nbd", "fixed:4", "on-site", ...
    work_hours: dict[str, float]

class WeekCalendar(NamedTuple):
    cutoff_hour: int = 17
    arrival_hour: int = 13
    staffed: tuple[int, int] = (8, 17)
    workdays: frozenset[int] = frozenset({0, 1, 2, 3, 4})

class OutageOdds(NamedTuple):
    build_id: str
    expected_unplanned_h: float
    expected_planned_h: float
    events_per_year: float
    p_outage_over_24h_1y: float
    p_outage_over_24h_5y: float
    wait_mean_h: float
    wait_p93_h: float
    mirror_second_failure_p: float | None
    mirror_unreadable_p: dict[str, float] | None   # by spec rate
```

## Algorithm

1. **Wait distribution, exact.** For each policy, evaluate the wait at
   every minute of a 168-hour week (10,080 points) from `WeekCalendar`;
   this is the full distribution, not a sample, and it is deterministic.
   Each part's outage duration distribution is wait + work.
2. **Rates.** λ_part = afr × (1/H) Σ_hours q10^((T_h − 22)/10), with the
   closet hours from the trace's own scenario (no new randomness).
3. **Expected hours.** E[D] = Σ_parts λ_part × E[duration_part]
   (Poisson events, renewal-reward; failures are rare enough that overlap
   is negligible, which the tests check: Σλ < 0.05).
4. **Tail.** Events are Poisson thinned by P(duration > 24 h):
   λ_long = Σ λ_part × P(duration_part > 24 h), and
   P(at least one long outage in Y years) = 1 − exp(−Y λ_long).
   Compound events (two shorter outages summing past 24 h) are below
   10⁻⁴ a year here and are reported as a bound, not added.
5. **Mirror exposure.** Window W = drive wait + swap + rebuild;
   P2 = 1 − exp(−λ_drive W); P_URE = 1 − exp(−8 × capacity × rate) for
   each spec rate; both shown, with the drive capacity a build field.
6. **Recommendation line.** For each build pair, the change in
   P(long outage over 5 years); the page ranks the builds by that, not by
   expected hours, and says why.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeT160/backend/app/engine.py`: `REPAIR` (next business day
  23 + 1 h, four-hour 4 + 1, spare on shelf 0 + 1, second server 0 + 2),
  `DRIVE_SWAP_HOURS` 0.5, `RESTORE_HOURS` 6, `REBUILD_HOURS` 6, the fixed
  `_SCRIPT` (supply on day 200, drive on day 290), `exposed_points()`
  (supply and processor always; no system board), `build_rows()` with
  `psu_fault_hours`, `drive_fault_hours`, `downtime_hours` from the script.
- No rates, no calendar, no distribution anywhere; DCI-231 draws the
  exposure rings and downtime band from the same script.

## Implementation steps

1. Look up published sources for the rates (Backblaze drive statistics
   for a drive AFR; any Dell or industry MTBF for a 300 W cabled supply;
   Dell's ProSupport next-business-day terms for the request cutoff and
   arrival window) and record each in `CONSTANTS` with its source or
   `estimated=True`.
2. Write `DellPowerEdgeT160/backend/app/odds.py` (pure) with the data
   model above; tests pin 49.2 / 41.0 / 20.0 / 92.0 h, 93 % and 40 %,
   14.5 h and 24 %, ×1.07, the five expected-hours rows, 1.55 % and 7.5 %,
   9.5 × 10⁻⁵ and the URE table.
3. Add "system board" to `exposed_points()` behind a flag (default on),
   with the DCI-231 ring count updated and noted.
4. `/api/odds` and an Odds panel beside the build table: wait histogram
   over the week, expected hours, the 5-year long-outage odds, the mirror
   exposure lines. The scripted year stays as is; its 23 h is labelled
   "a Monday-to-Thursday afternoon fault".
5. Independent check: a second implementation by Monte Carlo over 10⁶
   seeded fault times in `tools/` (not in the engine) must agree within
   0.5 %.

## Acceptance criteria

- The exact week integration and the Monte Carlo check agree within 0.5 %
  on every wait statistic.
- Expected hours equal Σ λ × E[duration] for every build, and the
  four-hour build's long-outage probability is exactly 0.
- The trace and its golden digest are unchanged except for the system
  board's ring, which is called out.
- Every rate and calendar figure carries a source or an estimate flag.

## Effort estimate with reasoning

XL, deep reasoning: the arithmetic is short once the model is right, but
getting it right means deciding what a service level's clock really is
(request cutoffs, weekends, holidays left out and said so), separating
planned from unplanned work on a box with cabled drives, treating the
URE spec as a bound rather than a forecast, and verifying a calendar
integration against an independent simulation. The token cost is in
those design and verification passes, and in sourcing rates honestly.

## Risks

- Every rate is an estimate until sourced; the panel must lead with the
  ordering of builds (robust to the rates) and show the numbers second.
- Holidays and regional business hours change the tail; the calendar is a
  parameter and the default is stated.
- URE spec rates overstate field reality; showing both classes and the
  word "specification" keeps the claim honest.

## Status history

- 2026-12-16: Proposed (catalog run, 12:00 ET slot, started from the
  channel). Engine constants read at `5f368ec`; every figure from a
  scratch prototype of the algorithm above with the stated estimates.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
