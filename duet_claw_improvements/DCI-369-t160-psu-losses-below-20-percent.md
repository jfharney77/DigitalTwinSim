# DCI-369 What DellPowerEdgeT160's supplies lose below 20 % load: a fixed + I²R loss curve fitted to Dell's three published points gives 86.3 % for the 500 W Platinum at the twin's 60 W idle (the engine holds 90 %), so the larger supply saves about 39 kWh a year, not 59, and standby draws about 15 W at the wall, not 7 (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

`DellPowerEdgeT160/backend/app/engine.py` interpolates Dell's efficiency
targets at 20, 50 and 100 % load, and below 20 % (where Dell's table is
blank) holds the 20 % figure, setting `efficiency_published = False` and
calling the kWh "a best case". It is the right warning, but the twin's own
loads put the 500 W supply below 20 % for the whole year (idle 60 W is
12 %, work 100 W is exactly 20 %), so its "best case" is the number the
page compares supplies with.

A power supply's losses have a well-known shape: a fixed part (control,
housekeeping, switching and core losses), a part proportional to output
(rectifier and diode drops) and a part proportional to the square of the
current (copper and MOSFET I²R). Fitting L(P) = a + bP + cP² to Dell's
three points gives a physically grounded curve below 20 %, with no new
data.

## Figures (scratch prototype of the fit below)

Dell's targets (Technical Guide Table 27, 115 V, as in `PSU_SPECS`):
300 W Bronze 82 / 85 / 82 %; 500 W Platinum 90 / 92 / 89 %.

Loss at each point L = P(1/η − 1). Exact fit through three points:

- **300 W Bronze:** a = 8.61 W, b = 0.0473, c = 0.000478 /W, all positive.
- **500 W Platinum:** the exact fit gives b = −0.0074, which no real
  supply has, so constrain b = 0 and fit a and c by least squares:
  a = 8.78 W, c = 0.000212 /W, which still passes within 0.2 point of all
  three targets (90.2, 91.9, 89.0 %).

| DC load | 300 W fit | 300 W engine | 500 W fit | 500 W engine |
|---|---|---|---|---|
| 6 W standby | 40.2 % (14.9 W wall) | 82.0 % (7.3 W) | 40.6 % (14.8 W) | 90.0 % (6.7 W) |
| 60 W idle | 82.0 % (73.2 W) | 82.0 % | 86.3 % (69.5 W) | 90.0 % (66.7 W) |
| 100 W work | 84.7 % (118.1 W) | 83.3 % (120.0 W) | 90.2 % (110.9 W) | 90.0 % (111.1 W) |

Duty-weighted year (2,080 working hours, 6,680 idle, the engine's split):
300 W **734 kWh** (engine 737); 500 W **695 kWh** (engine 678). The
twin's case for the larger supply is 59 kWh a year; the fitted curve makes
it **39 kWh**, a third smaller. The 300 W unit barely moves, because the
twin chose its idle load to sit on the first published point.

## Motivation

The comparison of the two supplies is one of the twin's six build rows,
and its sign is right but its size is set by an assumption the engine
itself flags. A small office deciding whether the Platinum unit pays for
itself reads that number.

## Current state

Read on `add-ai-factory-twins` (`5f368ec`):

- `engine.py`: `PSU_SPECS` with `targets`; `efficiency()` with straight
  lines between points and the 20 % value held below; `FIRST_PUBLISHED_LOAD`;
  `wall_watts_for`, `year_kwh`, `psu_rows()` with `year_kwh_is_best_case`.
- `LOAD_STANDBY` 6 W, `LOAD_IDLE` 60 W, `LOAD_WORK` 100 W (estimates).
- No loss model anywhere in `twinkit`; DCI-065 (hot spare) and DCI-251
  (T560 AC ledger) use the published points or a flat 92 %.

## Proposed design

1. `twinkit/psuloss.py` (pure, shareable):
   `fit_loss(rated_w, points: [(load_frac, eta)]) -> (a, b, c)` with the
   constraint a, b, c ≥ 0 (exact solve when it gives non-negative
   coefficients, else non-negative least squares over the three points);
   `efficiency(P, coeffs)` and `wall_watts(P, coeffs)`.
2. In the T160 engine, `efficiency()` keeps the published straight lines
   from 20 % up and uses the fitted curve below 20 %, returning
   `published=False` there as now. A `loss_model` switch ("hold" or
   "fitted", default "fitted") keeps the old behaviour available.
3. `psu_rows()` gains `idle_efficiency_fitted`, `year_kwh_fitted` and the
   coefficients, and the page's supply table shows both kWh figures.
4. Narration: "Below 20 % Dell publishes no figure; this curve is fitted to
   the three it does publish."

## Implementation steps

1. Write `twinkit/psuloss.py` with tests pinning both coefficient sets,
   the table above and the two years (734 / 695 kWh), plus a property test
   that efficiency is increasing in load below the 20 % point.
2. Switch the T160 engine; update its golden trace with a note on which
   fields moved (standby and idle wall watts, kWh).
3. Offer the module to T560 (its flat 92 %) in a follow-up line, not in
   this item.

## Acceptance criteria

- Fitted curves pass within 0.25 point of every published target.
- No coefficient is negative.
- With `loss_model="hold"` the engine's output is byte-identical to today.
- The build table shows 734 and 695 kWh for the two supplies at the
  default loads.

## Effort estimate

M (3 to 5 hours): a 3-point fit with a non-negativity fallback, an engine
switch and two table columns. The physics is standard; the work is tests
and keeping the old path.

## Risks

- Three points fit three coefficients exactly, so the curve below 20 % is
  an extrapolation of a physical shape, not a measurement; the UI keeps
  `published=False` there.
- Real supplies add burst-mode tricks at very light load that beat the
  fixed-loss line; the standby figure (about 15 W at the wall) may be
  pessimistic. A measured standby figure for the T160, if one is found,
  replaces the fit at that point.

## Status history

- 2026-12-16: Proposed (catalog run, 12:00 ET slot, started from the
  channel). Dell's targets read from `PSU_SPECS` at `5f368ec`; all fitted
  figures from a scratch prototype here.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
