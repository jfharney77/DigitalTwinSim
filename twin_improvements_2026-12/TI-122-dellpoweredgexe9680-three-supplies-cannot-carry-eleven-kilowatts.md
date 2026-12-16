# TI-122 DellPowerEdgeXE9680: six supplies are not N+N at this load, because three of 2,800 W give 8.4 kW against the twin's own 11 kW
- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The power step's technical text calls the bank "six supplies, N+N-capable" and
sized for about 11 kW. By the twin's numbers that does not hold: losing a whole
feed leaves 3 x 2,800 = 8,400 W, short by 2,600 W. Five of six give 14,000 W and
four give 11,200 W. The distinction decides how a rack is fed, so the twin should
show it and not assert the opposite.

## Current state
- `DellPowerEdgeXE9680/backend/app/engine.py`: step 1 technical text "PSU bank (six
  supplies, N+N-capable)"; `power_watts=11000` at `ready`.
- `anatomy.py` (psu-bank) and `catalog.py` (psu-2800): 2,800 W x 6, "supplies can
  fail or be swapped", with no count and no feed case.
- No test relates supply capacity to draw.

## Proposed design
- Pure `psu_ledger(live, watts_each, load)` -> usable, headroom, sufficient.
- A small table on the power-on page: 6, 5, 4 and 3 supplies against the current
  step's draw, with "one feed lost" marked on the 3 row.
- Correct the step text: two supplies may fail by arithmetic; a whole feed may not
  without the server drawing less.
- If Dell documents a 3+3 mode with power reduction, name it and show the cap it
  implies: (8,400 - non-GPU watts) / 8 per GPU, with non-GPU watts an estimate.
- The trace's numbers are unchanged; one text string changes, so its golden digest
  is accepted as a correction.

## Implementation steps
1. Read Dell's XE9680 technical guide for supply ratings (2,800 and 3,200 W
   options), redundancy modes and low-line behaviour.
2. Ledger and tests; fix copy at all levels; add the table.
3. `grep` Learn and CustomerSetup for quoted redundancy claims.

## Acceptance criteria
- 3 x 2,800 < 11,000 is pinned by a test, and no served string says N+N or 3+3
  without the word "reduced" or a sourced mode beside it.
- The table reads 8,400 / 11,200 / 14,000 / 16,800 W.
- Step count, phases and watts unchanged.

## Sources to confirm
Dell's redundancy wording and supply options (not read for this spec). The 11 kW
is the twin's illustrative figure and the table must say so.

## Risks
With 3,200 W supplies three give 9,600 W, still short of 11 kW, but a lower real
draw could change the verdict. Keep the claim tied to the twin's figure and let
the reader enter a measured one.
