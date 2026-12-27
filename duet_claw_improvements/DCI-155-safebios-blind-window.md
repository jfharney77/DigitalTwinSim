# DCI-155 How long an altered BIOS goes unseen in DellSafeBIOS: 12 hours on average with the 24-hour check, about 9 with a check after every daily boot, and 22 when 3 in 10 checks find the laptop offline

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

DellSafeBIOS's trace alters the modelled firmware and then waits for the
next scheduled off-host verification, "up to 24 hours" later, which the
twin uses as the worst case. That is one point of a distribution. Three
facts the twin already carries decide the whole of it: checks run every
24 hours by default (`CHECK_INTERVAL_MINUTES`), a security assessment
also runs 15 minutes after Windows starts (`FIRST_CHECK_MINUTES`, from
Dell's support article), and a check made while the device is offline
ends with code 13 and no verdict (`CODE_NETWORK_ERROR`).

This item adds a small model of the **blind window**, the time from the
alteration to the first verdict that sees it, and a planner that says
what interval a fleet needs for a target:

- Periodic checks only, always online: the alteration lands at a uniform
  point in the interval, so the mean is T/2 = 12 h and the 95th
  percentile 22.8 h.
- Periodic checks plus a check after each boot, with boots as a Poisson
  process of rate ρ: mean = (1/ρ)(1 − (1 − e^(−ρT))/(ρT)) plus the
  15-minute delay. A laptop rebooted once a day: 8.8 h (8.95 h with the
  delay, seeded check); a server rebooted weekly: 11.5 h.
- Offline checks: if each check fails with probability q and the next
  attempt is the next scheduled one, the mean is T/2 + T·q/(1 − q). At
  q = 0.3 the mean is 22.3 h and the 95th percentile 63 h, with a seeded
  maximum near 279 h: an often-offline laptop more than doubles its
  window. A daily boot check brings that to 14.1 h.
- Interval needed for a target: with q = 0.3 and no boot checks, a mean
  under 8 h takes T = 8 h (7.4 h mean, 21 h at the 95th percentile, three
  checks a day per device); T = 4 h gives 3.7 h and six checks a day.

## Motivation

- The twin's honest longest stage is the wait between alteration and the
  next check, and its copy already says "keep that figure in mind". The
  figure it gives is a bound; readers who manage fleets need the mean and
  the tail, and what offline laptops do to them.
- The model shows a design option the twin can name without claiming it
  for the product: retrying a code-13 check when the network returns
  (mean T/2 + q·d for offline spells of mean length d) instead of waiting
  a full interval. Dell does not document such a retry; the twin must say
  that it is a design option, not a feature.
- No catalog item touches DellSafeBIOS. `TWIN_IMPROVEMENTS.md` has no
  entry for it.

## Current state

- `DellSafeBIOS/backend/app/engine.py`: `CHECK_INTERVAL_MINUTES = 24 *
  60` ("Dell's documented default interval"), `FIRST_CHECK_MINUTES = 15`
  (Dell's support article), `CODE_PASS = 0`, `CODE_FAIL = 1`,
  `CODE_NETWORK_ERROR = 13`. The blind-window step's expert line reads
  "Bounded by the 24 h schedule"; the trace models the worst case.
- `visual_adoption.json` charts undetected-tamper minutes as a line; no
  distribution.

## Proposed design

- `DellSafeBIOS/backend/app/window.py`:
  - `mean_periodic(T, q)` = T/2 + T·q/(1 − q).
  - `mean_with_boots(T, rho, delay)`: the closed form for q = 0, plus
    `delay`.
  - `simulate_window(T, rho, q, delay, n, seed)` → mean, p95, max, a
    seeded Monte Carlo that is the reference for the general case (boots
    and offline together).
  - `interval_for(target_mean_h, rho, q)`: the largest T (in whole hours,
    or Dell's selectable values if the agent offers a list) that meets
    the target, and the checks per device per day it costs.
- Fleet view: `checks_per_day(devices, T, rho)` so a reader sees what a
  shorter interval costs in verifications sent.
- Twin changes: a `BlindWindowPanel` beside the existing counters with
  sliders for interval, boots per day and offline share, showing mean,
  95th percentile and the trace's own worst case (24 h) on one bar. An
  additive `offline-laptop` scenario in which the first scheduled check
  returns code 13 and the verdict comes a day later. The default trace
  keeps its digest.

## Worked table (seeded, n = 200,000, seed 3; delay 0.25 h)

| Interval | Boots | Offline q | Mean h | p95 h | Max h |
|---|---|---|---|---|---|
| 24 | none | 0 | 12.0 | 22.8 | 24.0 |
| 24 | daily | 0 | 8.95 | 21.1 | 24.0 |
| 24 | weekly | 0 | 11.5 | 22.6 | 24.0 |
| 24 | none | 0.3 | 22.2 | 63.1 | 278.6 |
| 24 | daily | 0.3 | 14.1 | 40.1 | 180.1 |
| 12 | none | 0.3 | 11.1 | 31.5 | 139.3 |
| 8 | none | 0.3 | 7.4 | 21.0 | 92.9 |
| 4 | none | 0.3 | 3.7 | 10.5 | 46.4 |

Closed forms agree: 12 h; 8.83 h for daily boots without the delay;
22.29 h for q = 0.3.

## Implementation steps

1. Re-read Dell's Trusted Device documentation for the interval's
   allowed values, whether the boot-time assessment includes BIOS
   verification, and any retry after code 13; record what is documented
   and keep the rest labelled as design options.
2. Write `window.py` with the closed forms checked against the seeded
   simulation (within 1 %), the table pinned and a monotonicity test
   (shorter T or more boots never lengthens the mean).
3. Add the `offline-laptop` scenario and the panel; keep the default
   digest.

## Acceptance criteria

- `mean_periodic(24, 0) == 12`, `mean_periodic(24, 0.3)` ≈ 22.29,
  `mean_with_boots(24, 1/24, 0)` ≈ 8.83, and the seeded table matches.
- The panel labels the boot check and any retry as documented or not,
  from step 1.
- The default trace's golden digest is unchanged.

## Effort estimate

M, about 3 to 5 hours: three closed forms, one seeded simulator, one
scenario and one panel. The documentation read in step 1 may take as long
as the code.

## Risks

- If the 15-minute assessment does not include BIOS verification, the
  boot rows must be removed or shown as a design option.
- Offline checks are not independent (a laptop offline for a week fails
  every check that week); the q model understates the tail. A two-state
  online/offline Markov chain is the next step if the panel's numbers are
  used for planning.

## Status history

- 2026-12-09: Proposed (08:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/window.py, app/scenarios.py and BlindWindowPanel.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
