# TI-047 DellCircularDesign: every gram of cobalt and gold could be lost and the mass ledger would still read 95% recovered
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace says in words that 34% recycled overall does not mean 34% of the cobalt, then accounts
only in total kilograms. Split the same 10,000 kg by material.

## Current state
- `DellCircularDesign/backend/app/engine.py`: `REUSED_KG` 6,200, `RECLAIMED_KG` 3,350, `LOST_KG`
  450, asserted to sum to `COHORT_MASS_KG`.
- The first step's prose names aluminium, steel, copper, cobalt, lithium and plastics and warns that
  recovery is uneven. No field or drawing carries any of them.
- `levers.py` (DCI-200) ranks levers by total virgin mass per device-year.

## Proposed design
A composition table as data: material, kg in the cohort (summing to 10,000), recovery yield when
shredded. Rows: aluminium, steel, copper, plastics, glass, cells' cobalt, lithium, gold, other.
Refurbished units keep their materials whole; only the reclaimed stream applies yields, so
per-material `reused + reclaimed + lost = input`, and the columns must still sum to 6,200 / 3,350 /
450. Show two headline rates side by side: by mass, and the lowest critical-material rate.
Illustration (estimates): 40 g of cobalt and 0.2 g of gold per laptop is 200 kg and 1 kg in the
cohort; both fit inside the 450 kg lost.

API: `GET /api/materials`. UI: a row per material under the trace's recover step, bar widths by
mass with a second column on a per-material scale. Default trace unchanged.

## Implementation steps
1. Add `materials.py` (pure) and check the column sums at import, as the engine does.
2. Endpoint, panel, five-level captions.
3. Link the recover and sort steps to the panel.
4. While there: DCI-200's record notes a sentence crediting the rise to 46% to service life that the
   mass balance does not support; ask the owner and fix it in the same change if agreed.

## Acceptance criteria
- Every material closes exactly in integer grams.
- Column sums equal the trace's three totals.
- Setting cobalt yield to zero changes the mass recovery rate by less than 2.5 points.
- Each row carries `estimate` or a source that was opened.
- `/api/lifecycle` is byte-identical.

## Sources to confirm
- Laptop bill of materials and recovery yields: look for Dell product carbon footprint reports and a
  published teardown or LCA study; until one is opened, every figure is an estimate.
- Cobalt per watt-hour depends on cathode chemistry, which Dell's pages may not state.

## Risks
- A precise-looking table of guesses; keep two significant figures and label the whole panel.
- Some laptops' cells use little or no cobalt, so the row is illustrative of the class.
