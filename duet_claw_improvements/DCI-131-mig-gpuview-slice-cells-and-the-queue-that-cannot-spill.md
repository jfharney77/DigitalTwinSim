# DCI-131 Draw the wall on NvidiaMIG's GpuView: one cell per SM slice filled to what it delivers, the saturated instance's 300 queued units stopped at its lane edge, and the 210 idle units next door hatched

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

NvidiaMIG's one idea is isolation: an instance gets its own slice of the
GPU, no more and no less. The trace proves it with numbers on the
`saturate` step (instance 2 asks for 500 units of work, its two SM slices
can deliver 200, and the other three instances sit on 210 idle units it is
not allowed to use, so `idleCapacityStrandedPercent` is 30.0), but
`GpuView` draws the step the same way it draws `running`: four lanes, the
blocks lit or not, and a text tag reading "FULL, work queued".

This item draws the wall itself:

1. **Slice cells.** Each instance's `sm-iN` block is divided into one cell
   per SM slice (the anatomy already sizes the block at `SM_UNIT` = 8 per
   slice). Each cell fills from the left to the instance's delivered share
   (`deliveredUnits / size`), so instance 1 reads 61 %, instance 3 70 %
   and instance 4 28 % on `running` and `saturate`.
2. **Idle hatching.** The unfilled part of every running instance's cells
   is hatched on the steps where some other instance has unmet demand, and
   only then. On `saturate` that is 78 + 60 + 72 = 210 units, exactly the
   engine's stranded figure (30 % of 700).
3. **The queue that cannot spill.** Under the saturated lane, a demand bar
   on the same scale (8 map units per 100 units of work) runs to the lane's
   right edge and stops at a solid wall mark, with a chevron and the label
   "+300 queued". The bar never crosses into a neighbouring lane, because
   that is the lesson.
4. **The time-slicing ghost.** A thin dashed outline on each lane shows
   what time-slicing would have delivered (`cfDeliveredUnits`: 96, 480, 96,
   28 on `saturate`), so the reader sees the neighbours shrink under the
   alternative and instance 2 nearly get its way.
5. **The fault.** On `fault` the faulted lane's cells empty and cross, while
   the other three keep their fill, and the time-slicing ghosts all drop to
   zero, which is the twin's "no fault isolation" sentence as a picture.

## Motivation

- `saturate` is the twin's long stage (`cycleCost` 6, elapsed 120 s to
  1,920 s). The reader dwells there longest and the map changes least.
- The 30 % stranded figure is the trace's best number and is only a counter
  today. Hatching exactly those 210 units on the map makes the counter
  checkable by eye.
- The counterfactual (`cfDeliveredUnits`, `cfNeighboursDisturbed`) is
  computed on every step and never drawn.
- `GpuView` is not touched by any existing item (DCI-049's planner works in
  `PlanPanel`).

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`; `main` has no MIG twin.

- `NvidiaMIG/frontend/src/components/GpuView.tsx` (301 lines): instance
  lanes derived from region ids (`-iN`), lane outlines dashed for
  faulted, reset or absent instances, region rectangles with fitted labels,
  and one text tag per lane from `INSTANCE_TAG`. It takes `instancePhases`
  but no demand or delivery figures.
- `NvidiaMIG/backend/app/anatomy.py`: `LAYOUT` is 2g.20gb at memory slices
  0, 2 and 4 and 1g.20gb at 6; `SM_UNIT = 8.0`, `LANE_H = 9.0`; each
  `GpuRegion` carries `sm_slices`.
- `NvidiaMIG/backend/app/engine.py`: `UNITS_PER_SLICE = 100`, `SIZES` from
  the profiles; `SliceState` carries `demand_units`, `delivered_units`,
  `cf_delivered_units`, `idle_capacity_stranded_percent` and its
  counterfactual. Running the engine gives, on `saturate`: demand
  [122, 500, 140, 28], delivered [122, 200, 140, 28], time-slicing
  [96, 480, 96, 28], stranded 30.0 %.
- `NvidiaMIG/frontend/src/App.tsx` passes `instancePhases` to `GpuView`
  only.

## Proposed design

- New pure helper `NvidiaMIG/frontend/src/sliceCells.ts`:
  - `cellsFor(region, delivered, size)` returns one `{x, w, fill}` per SM
    slice, `fill` in 0..1, filling cells left to right.
  - `idleUnits(states)` returns per-lane idle units, non-zero only when
    some other existing instance has `demand > delivered`.
  - `queueBar(region, demand, size, laneRight)` returns the bar's
    geometry, clipped at `laneRight`, and the overflow in units.
- `GpuView` gains optional `demandUnits`, `deliveredUnits` and
  `cfDeliveredUnits` props. Without them it draws exactly as today (so the
  anatomy page and the tour are unchanged).
- Hatch with the shared pattern from `@twinsim/twin-ui` if one exists,
  otherwise one `<pattern>` in this component; colours from
  `kindStyles`, the wall mark in the existing `ERROR` colour only while the
  queue is non-empty.
- The aria-label gains one clause per lane ("instance 2 delivers 200 of
  500 asked; 300 queued; 210 idle units elsewhere it cannot use").

## Implementation steps

1. Write `sliceCells.ts` with Vitest cases on the engine's `running`,
   `saturate` and `fault` states (copied as fixtures from a `simulate()`
   run): cell fills, idle total 210 on `saturate`, overflow 300, idle 0 on
   `running`.
2. Pass the three arrays from `App.tsx` into `GpuView`.
3. Draw cells, hatching, the queue bar with its wall and chevron, and the
   dashed time-slicing outline; check label collisions at the smallest
   lane (instance 4, one slice).
4. Extend the aria-label and add the new marks to the legend.
5. Run the twin's build, the smoke check and the contrast check (DCI-035's
   `e2e/svg_contrast.json`).

## Acceptance criteria

- On `saturate`, the hatched area across lanes 1, 3 and 4 sums to 210 units
  and the queue bar's overflow label reads 300; both match the trace.
- On `running` and `steady` nothing is hatched and no queue bar is drawn.
- No mark from one lane crosses into another lane's band.
- Without the new props, `GpuView` renders byte-identically to today.
- Vitest cases pass; the backend golden digest is unchanged (no backend
  change).

## Effort estimate

M (about 4 hours). One small layout helper with tests and three layers in
an existing component; the numbers already exist in the trace. The care
goes into legibility at the one-slice lane.

## Risks

- A one-slice lane is 8 map units wide; the fill and the hatch may need a
  minimum visible width. Mitigation: draw hatching under the fill and keep
  the "+300 queued" label outside the lane on the right margin.
- The time-slicing ghost adds a fourth thing to read. If it crowds the
  map, move it behind a "compare with time-slicing" toggle in
  `SliceControls`.

## Status history

- 2026-12-08: Proposed (16:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing sliceCells.ts and the backend change with tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
