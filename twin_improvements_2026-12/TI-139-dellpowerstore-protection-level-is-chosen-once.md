# TI-139 DellPowerStore: how many drive failures the pool survives is chosen at initialization, and past about 19 drives the double-parity choice costs no capacity
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The power-on trace assembles the pool as if there were nothing to decide.
There is one decision, made then and hard to revisit: tolerate one drive
failure or two. Its price depends on the drive count. Add that planner.

## Current state
- `DellPowerStore/backend/app/engine.py` step 9 describes the dynamic
  resiliency engine: slices, distributed parity and spare. No widths, no
  tolerance level, no usable figure.
- No file in `backend/app` mentions a double-failure tolerance choice
  (searched `engine.py` and `catalog.py` for "double", "single", "tolerance").
- `writeburst.py` and `failover.py` cover the write cache and node loss.

## Proposed design
- A pure `resiliency.py`, `GET /api/resiliency?drives=&tolerance=1|2`, and a
  panel on `#components`.
- Rules (to confirm): single tolerance uses 4+1 below 10 drives and 8+1 from
  10; double uses 4+2, then 8+2, then 16+2 from 19 drives; one drive's worth
  of spare per 25 drives; slots limit data drives to 21 with four NVRAM.
- Usable share = `(drives - spare) / drives * k / (k + p)`, before metadata
  and data reduction.
- At 21 drives: 8+1 and 16+2 are both 88.9 % parity efficiency, so the second
  failure is free. At 10 drives: 8+1 keeps 80 % of raw, 8+2 keeps 72 %.
- Show a row per drive count from the minimum to 21 for both choices, the
  stripe drawn as cells, and the note that the choice is set when the
  appliance is initialized.
- A step-9 sentence names the choice; numbers stay in the panel.

## Implementation steps
1. Read Dell's documentation and correct the width table before coding.
2. Write `resiliency.py` with the table pinned.
3. Add the endpoint, the panel and a catalog option for the two levels.
4. Author levels 1, 3 and 5.

## Acceptance criteria
- Every row satisfies the usable formula exactly.
- Double tolerance never yields more usable capacity than single at the same
  drive count.
- At drive counts where 16+2 is legal, double and single parity efficiency are
  equal.
- Illegal combinations are refused with the rule named.
- Only the step-9 prose changes in the power-on golden.

## Sources to confirm
- Dell's "Introduction to the Platform" (H18149) or the Dynamic Resiliency
  Engine paper: widths by drive count, minimum drive counts, spare rule, and
  whether the tolerance level can be changed later. All rules above are from
  memory.
- Differences between 500T to 9200T and QLC models.

## Risks
- If widths are chosen per expansion or mixed within an appliance, a single
  formula per drive count is wrong; model resiliency sets as Dell describes.
- Usable before reduction will not match Dell's sizer; say what is excluded.
