# TI-023 DellProRugged14: hot swap keeps one shift alive, but round-the-clock work is limited by how fast the charger refills the packs that come out
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace ends having delivered 118.4 Wh, more than the 107 Wh installed, because charged spares walked in. Nothing shows where they were charged. Three shifts a day at that draw use 355 Wh, or 6.6 full packs, per laptop. A charger bay that refills a pack in 2.5 h (estimate) turns out 9.6 packs a day, so one bay supports about 1.4 such laptops, and a crew with too few bays runs out of spares on day two however many packs it owns.

## Current state
- `DellProRugged14/backend/app/engine.py`: `run_shift()` inserts spares that are always at 53.5 Wh; pulled packs disappear from the ledger.
- `builds.py` and `cold_shift.py` cover other models and cold (DCI-217, 218). `PACK_WH_FULL = 53.5`.
- DCI-206 draws where the watts go. No planner covers charging or the spare pool; I found none in the DCI files that name this twin.

## Proposed design
- New pure module `backend/app/pool.py`, fed by `run_shift()`: the energy and the state of charge of each pack at the moment it is pulled.
- `pool(laptops, shifts_per_day, bays, packs_owned, charge_h)` steps the clock over several days: pulled packs queue for a bay, charge with a constant-current then taper curve (estimate), and go back on the shelf.
- Outputs: the first hour a worker finds no full pack (or none), the minimum bays and the minimum packs for a steady week, and charge cycles per pack per year.
- Also report the plain bound: bays needed >= daily Wh / (Wh one bay delivers per day).
- API: `GET /api/pool`. UI: `#pool` page with a shelf of packs drawn with their charge and a row of bays, scrubbed by hour.

## Implementation steps
1. Read Dell's battery-charger accessory page, if one exists, and the owner's manual charge times.
2. Write `pool.py` with property tests; endpoint, leveled prose, page, smoke route.

## Acceptance criteria
- Energy conservation: Wh into packs from bays equals Wh later drawn plus the change in stored Wh.
- With one shift a day, two spares and one bay, the pool never runs short.
- With three shifts, two laptops and one bay, a shortage occurs and its hour is reported.
- Adding bays or packs never makes the first shortage earlier.
- With enough bays, packs stop mattering beyond the peak number charging plus seated.
- `GET /api/shift` is byte-identical.

## Sources to confirm
- 53.5 Wh and hot swap are already sourced. Charge time, charger availability and the taper are estimates until a Dell page is read. ExpressCharge is listed as an option; use no figure for it unless read.
- Cycles per year is a count only; no wear model (DCI-063 covers aging).

## Risks
- Charging in the cold or heat stops (manual: 0 to 50 C for charging). Keep the planner indoors and say so.
- The shift's watts are illustrative, so the ratio of laptops per bay is too; expose watts as an input.
