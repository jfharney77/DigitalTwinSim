# DCI-191 Draw the move on DellPowerEdgeR9825's NodeView: 104 workload pips that leave the old row server by server, a 512-cell core grid on the two processors that fills to 416, and the empty old row drawn as the way back that still burns 3,250 W for 168 hours

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

`NodeView` draws the thirteen old 2U servers on the left and the opened-up
R9825 on the right, and lights regions as the trace plays. What moves in
the trace, though, is workloads, cores and watts, and none of those are on
the map: they appear only as one line of text under it in `App.tsx`
(`workloadsOnOld · R9825 workloadsOnNew · stranded · retired · W · U`).
This item puts them on the map: each workload is a pip that sits in its
old server and travels to the R9825, each committed core is a filled cell
on the processor it runs on, and an old server that is still powered but
holds nothing is drawn as what it is in the project, the way back, with
its idle watts beside it.

## Worked check (unchanged engine, run on `add-ai-factory-twins` 5a22ed8)

| Step | Phase | On old | On R9825 | Cores committed / 512 | Old servers powered | Old W | New W | Rack units |
|---|---|---|---|---|---|---|---|---|
| 0 | legacy | 104 | 0 | 0 | 13 | 5,200 | 0 | 26 |
| 1 | rack | 104 | 0 | 0 | 13 | 5,200 | 0 | 29 |
| 3 | post | 104 | 0 | 0 (512 online) | 13 | 5,200 | 600 | 29 |
| 5 | pilot | 96 | 8 | 32 | 13 | 5,050 | 696 | 29 |
| 6 | migrate | 0 | 104 | 416 | 13 | 3,250 | 1,848 | 29 |
| 7 | soak | 0 | 104 | 416 | 13 | 3,250 | 1,848 | 29 |
| 8 | retire | 0 | 104 | 416 | 0 | 0 | 1,848 | 29 |
| 9 | reclaim | 0 | 104 | 416 | 0 | 0 | 1,848 | 3 |

From `plans()`: the pilot empties `old-s01` alone (`_PILOT = (0, 8, 8, …)`),
which is why old watts drop by exactly 150 W (400 W loaded to 250 W idle).
From step 6 to step 8 all thirteen servers are empty and powered:
13 × 250 W = 3,250 W, held from 384 h to 552 h of elapsed time, which is
168 hours and 546 kWh spent on keeping the way back open. Committed cores
are 4 per workload (`CORES_PER_WORKLOAD`), so 416 of 512 with 96 left as
headroom.

## Motivation

The twin's one idea is "consolidation, and the arithmetic is the argument".
Today the arithmetic is in a ledger chart and a line of text, while the map
shows boxes lighting up. A reader should be able to watch eight pips leave
the first server at the pilot, see the core grid fill, and notice that for
a week the old row is empty but warm. That last picture is the part of the
project most people forget to budget, and the map is the place to show it.

## Current state

- `DellPowerEdgeR9825/frontend/src/components/NodeView.tsx` (241 lines):
  data-driven regions from `anatomy.py` (13 `legacy` regions `old-s01` to
  `old-s13`, each 22 × 3.6; `cpu-1` and `cpu-2` each 13 × 15; a
  `footprint` region `new-3u`), two faint outlines (`OLD ROW · 13 × 2U`
  and the chassis), `active` lighting. No pips, no cells, no watts.
- `App.tsx` lines 301 to 304 print the totals as text under the map.
- `backend/app/engine.py`: `Plan` holds per-server occupancy and power
  (`old` tuple and `powered` tuple) but `ConsolidateState` exposes only
  totals.

## Proposed design

1. **Additive trace fields** (engine, no change to existing fields or
   golden values of existing fields): `oldPerServer: list[int]` (13
   entries, workloads on each old server) and `oldPoweredPerServer:
   list[bool]`, both straight from the step's `Plan`. Totals stay as they
   are and a test checks `sum(oldPerServer) == workloadsOnOld`.
2. **Pips in each old server:** up to 8 small squares in a row inside each
   `legacy` region, filled in the workload colour. A pip that leaves is
   drawn for one playback tick on the `dc-network` region between the row
   and the server (a straight hop, no animation library), then lands.
3. **Core grid:** each `cpu` region gets a 16 × 16 grid of 256 cells.
   Committed cores fill from the top-left, 4 cells per workload, split
   evenly across the two processors (208 + 208 at step 6); online but
   uncommitted cells are drawn outlined; before step 3 the grid is absent.
   A small label under each processor gives `208 / 256`.
4. **The way back:** a `legacy` region that is powered and empty is drawn
   with a dashed outline and a warm ember dot, and the outline label
   becomes `WAY BACK · 13 × 250 W = 3,250 W`. Retired servers (step 8)
   go dark grey; reclaimed servers (step 9) fade to 20 % opacity.
5. **Rack-unit ruler:** a thin vertical bar beside the old row and the
   `new-3u` footprint, its height `rackUnitsOccupied` in rack units at the
   same scale (26, then 29, then 3).

Everything is drawn from trace fields; nothing is computed in the
component except layout.

## Implementation steps

1. Add the two fields to `ConsolidateState` in `models.py` and fill them
   in `_state`; tests: sums match totals on every step, `oldPerServer` at
   step 5 equals `[0] + [8] * 12`, all zero from step 6, powered all
   `True` through step 7 and all `False` from step 8.
2. Mirror the fields in `frontend/src/types.ts` (check the camelCase keys
   by hand, as the root CLAUDE.md asks).
3. Write `frontend/src/nodeGlyphs.ts` with pure helpers `pipCells(region,
   n)`, `coreCells(region, committed, online)` and `wayBackLabel(state)`,
   with Vitest cases on the table above.
4. Draw pips, grid, way-back styling and ruler in `NodeView` behind
   optional props so the anatomy page, which has no trace, draws exactly as
   today.
5. Update the tour copy for the pilot and soak steps to point at the pips
   and the ember.

## Acceptance criteria

- Pips on the map equal `workloadsOnOld` and `workloadsOnNew` on every
  step; filled cells equal `coresCommittedNew`.
- At step 6 and 7 every old server is dashed with an ember and the label
  reads 3,250 W; at step 8 none is.
- Anatomy page and tour layer peel unchanged when no trace is passed.
- `test_golden.py` digests change only by the two additive fields, recorded
  in one reviewed commit.
- Keyboard and screen-reader map still lists the same regions; pips and
  cells are decoration with an `aria-label` summary per region.

## Effort estimate with reasoning

M: two additive engine fields with small tests, one helper file with unit
tests, and layout work inside an existing data-driven SVG. No new physics.
About 4 to 5 hours including the golden re-record.

## Risks

- 512 cells in a 13 × 15 region are small (under 1 unit each); if they do
  not read, fall back to 64 cells of 8 cores each, keeping the counts in the
  label.
- The pip hop must not suggest live migration timing; copy says the move is
  drawn per step, not per second.
- `ConsolidateState` golden digests change; the commit must say only
  additive fields moved.

## Status history

- 2026-12-10: Proposed (16:00 ET slot). Table from running the unchanged
  engine on `add-ai-factory-twins` 5a22ed8; per-server occupancy read from
  `plans()`.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
