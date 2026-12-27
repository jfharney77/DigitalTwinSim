# TI-017 DellProMaxTowerT2: spare supply headroom costs about a dozen watts at idle and almost nothing under load

- **Category:** Intelligence
- **Priority:** P3
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The supply is chosen once, so the safe advice is to buy big for a future card. The twin says a big supply idles in the poor part of its curve and does not say what that costs. Answer it in kWh for the reader's own day, beside the list of cards each supply closes off.

## Current state
- `DellProMaxTowerT2/backend/app/engine.py` has `efficiency(load)`, `fit()` and `fit_matrix()`. The trace runs only on 1,500 W.
- From the engine at 85 W DC: wall 94.2 W on 360 W, 96.0 on 500, 99.2 on 750, 107.7 on 1,500. At 365 W DC: 410.1, 402.8, 397.1 and 404.3.
- No energy or annual figure exists. DCI-173 covers turbo and DCI-077 a different machine.

## Proposed design
- Pure `annual_kwh(psu, idle_dc, load_dc, idle_hours, load_hours, days)`.
- Planner: pick a build and a day (default 6 idle hours, 2 loaded, 250 days, illustrative); one row per supply: fits or not, wall watts at idle and load, kWh a year, and "largest card it could take later".
- Example: 500 W against 1,500 W at idle is 11.7 W, about 23 kWh over 2,000 idle hours, and about 100 kWh if left on all year.
- A price field (default blank) turns kWh into money; no default tariff.
- Below 20% load the curve is illustrative, so that span is drawn dashed and the idle difference is shown with a band.
- API: `GET /api/energy`. UI: a panel under the matrix. Trace unchanged.

## Implementation steps
1. `annual_kwh` and `upgrade_room(psu, cpu)`.
2. Endpoint with a validated build and hours.
3. Panel and efficiency curves.
4. Tests and golden accept.

## Acceptance criteria
- A supply that does not fit the build shows no kWh figure.
- kWh is linear in hours and days.
- The idle gap between 500 and 1,500 W is 11.7 W within 0.2.
- `upgrade_room` agrees with `fit()` for every card.
- Where a larger supply uses less at load, the table shows a negative difference and does not clamp it.

## Sources to confirm
- 80 PLUS Platinum certifies 10% only on some newer tiers and nothing at 6%; check the actual Dell units' test reports if any are published.
- Idle watts are illustrative.

## Risks
- The whole idle difference sits where the curve is an estimate. Lead with the order of magnitude.
- Dell's price difference between supplies is not in the twin and should not be guessed.
