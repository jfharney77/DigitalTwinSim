# TI-118 DellPowerEdgeT360: the capped card misses the general-use category by 0.1 bel, less than the 0.4 uncertainty the figures carry
- **Category:** Visual
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The hero counter turns two sound figures into a whole number of rooms, which hides
how close each build sits to a line. The twin's own note says the figures are
declared means with a stated uncertainty of 0.4 bels. The capped GPU build reads
5.9 operating against category 3's 5.8 ceiling. The uncapped build's 7.5 is
exactly 0.4 over category 4's 7.1, and Max Storage's 4.7 sits 0.3 under category
1's 5.0. Three verdicts that look certain are within the spread.

## Current state
- `twinkit/acoustic_categories.py`: `CATEGORY_LIMITS`, `category_for_pair()`.
- `DellPowerEdgeT360/backend/app/engine.py`: `_BUILDS` idle and operating bels;
  the uncertainty is one string in `CONFLICTS`. The table shows category only.

## Proposed design
- Pure `margins(idle, operating)`: distance to the ceiling of the assigned category
  and to the next quieter one, per mode; `near` is true when either is <= 0.4.
- A number line per build: the five ceilings as ticks, a dot for the declared
  figure and a 0.4 bel whisker. A build whose whisker crosses a tick is labelled
  "could read as category N on a given unit".
- `rooms_ruled_out` stays computed from the declared mean.
- Additive fields on `BuildRow`; trace steps unchanged. The function is in twinkit
  so the T560 can use it later.

## Implementation steps
1. Re-read the T360 guide's footnote on the declared values and record exactly
   what the 0.4 means (measurement uncertainty, or the K added for an upper limit).
   Word the chart to match.
2. Function, fields, chart, leveled caption, golden accept.

## Acceptance criteria
- Capped build: 0.1 over category 3 operating, `near` true.
- Quietest: 1.1 and 1.2 under category 1, `near` false.
- Categories and hero counter values are identical to today's.
- The chart passes the contrast check.

## Sources to confirm
The 0.4 figure as printed in Rev. A03 (the twin records it; this spec did not
reopen the guide). The capped build's idle figure is assumed unchanged, as today.

## Risks
If the 0.4 is a K value that only raises the figure (an upper limit), the whisker
is one-sided and quiet-side verdicts change while the capped build's gets worse.
Step 1 decides this before anything is drawn.
