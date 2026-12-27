# DCI-221 Draw where the heat goes on DellPowerEdgeXE8812's RackView: each board's cold-plate branch tinted by its coolant rise (0.1 °C at standby, 10.3 °C at full load), a branch stroke as thick as the board's 80 to 8,330 W, an island ring around each drawn board's four GPUs once fused (with "× 9" so the four drawn boards read as 36 domains), scale-out ticks when the SuperNICs join, and an empty "air" chute that stays at 0 W

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The XE8812 twin's lesson is "no fans at all": `airWatts` is 0 on every
step and `liquidWatts == itWatts` exactly. Today the rack map shows that
lesson only indirectly. `RackView` lights the active regions, the shared
`FlowLayer` moves markers along the flow paths, and the heat ledger chart
beside the map carries the watts. On the rack itself nothing shows how
much heat each board is putting into its branch, how warm the return is,
or that the 36 boards become 36 four-GPU islands rather than one big
NVLink domain.

This item adds one overlay to `RackView`, computed from fields the trace
already carries:

1. **Branch tint by coolant rise.** Every board's cold-plate branch is
   tinted from cool to warm by `coolantRiseC` (the engine's
   `Q = m·cp·ΔT`, the same for every branch because the 450 L/min design
   flow splits evenly, 12.5 L/min a board). Running the unchanged engine:
   0.0 °C on steps 0 to 2, 0.1 at step 3, 1.2, 4.9, 5.2, 5.5, then
   10.3 °C at full load (steps 8 and 9).
2. **Branch stroke by board watts.** The branch outline is as thick as
   `itWatts / 36`: 80 W (step 3), 980 W (4), 3,980 W (5), 4,180 W (6),
   4,480 W (7), 8,330 W (8 and 9). A square-root scale keeps the 80 W
   stroke visible next to the 8,330 W one.
3. **NVL4 islands.** The map draws 4 of the rack's 36 boards
   (`anatomy.BOARDS`, 144 GPUs / 4). From step 6 (`domainsFused == 36`)
   each drawn board's four GPU regions sit inside a rounded ring, one ring
   per board, with no ring joining two boards, and a small "× 9" badge
   beside the stack says each drawn board stands for nine. That is the twin's secondary lesson drawn: the
   NVLink domain stops at four GPUs by design.
4. **Scale-out ticks.** From step 7 (`fabricUp`) each drawn island gets
   one short tick out of its SuperNIC region, so the reader sees the
   islands join over the scale-out fabric, not over NVLink.
5. **An empty air chute.** A small vent glyph at the rack's front with
   a label that reads "air: 0 W" on every step and never fills, the
   counterpart of the branch strokes. A test pins that its fill is 0 on
   every step.

## Motivation

- XE8812 has one catalog item so far (DCI-125's coolant table touches it).
  This is its first visual item.
- The heat identity is the twin's whole point, and today it lives in a
  chart beside the map. Drawing it on the boards makes "every watt leaves
  in liquid" visible where the reader is already looking.
- The island rings make the NVL4-versus-NVL72 contrast with
  `DellPowerEdgeXE9712/` legible without reading the copy.

## Current state

On `add-ai-factory-twins` (5a22ed8):

- `DellPowerEdgeXE8812/backend/app/engine.py`: `heat_ledger()` (36 boards,
  every heat-producing kind on a branch), `coolant_rise_c()`
  (cp 3,800 J/kg·K, 1.02 kg/L), `DESIGN_FLOW_LPM = 450`, the per-board
  budgets `_STANDBY` to `_FULL`, and `simulate()` with ten steps
  (`off`, `fill`, `verify`, `power`, `boot`, `gpuinit`, `fuse`, `fabric`,
  `load`, `steady`). `PowerOnState` carries `itWatts`, `liquidWatts`,
  `airWatts`, `flowLpm`, `coolantRiseC`, `domainsFused`, `fabricUp`.
- `frontend/src/components/RackView.tsx` (184 lines): a data-driven rack
  elevation over `MapFrame`, with an `overlay` slot that `App.tsx` fills
  with the shared `FlowLayer`. It says in its own comment that there is
  deliberately no fan or airflow glyph.
- `backend/app/viz.py`: the heat ledger and the stacked chart.

Figures above come from running the unchanged engine.

## Proposed design

- `frontend/src/heatGlyphs.ts`, pure and unit-tested:
  - `riseTint(riseC, maxC = 10.3)`: a colour from the shared palette's
    cool-to-warm ramp, clamped; the ramp's end is the trace's own maximum
    rise, read from the trace, not typed.
  - `branchStroke(boardWatts, maxW)`: `0.4 + 2.2 * sqrt(w / maxW)` in
    anatomy units, 0 when the board draws nothing.
  - `islandRings(regions, fused)`: one ring per drawn board around its
    four GPU regions' (`gpu1-b1` to `gpu4-b1`, and so on) bounding box, or
    none before step 6, plus the badge text `× ${36 / drawnBoards}` read
    from `BOARDS_PER_RACK` and the drawn board count.
  - `fabricTicks(regions, fabricUp)`: one tick per drawn board from its
    `nic-<board>` region outward, toward the scale-out fabric.
  - `airChute(airWatts)`: the chute's fill fraction, which is
    `airWatts / itWatts` and therefore 0.
- A `HeatOverlay` component drawn next to `FlowLayer` inside
  `RackView`'s `overlay` slot, so `RackView` itself keeps its "no fan or
  airflow glyph" rule for its own regions. The air chute is an empty
  outline with a struck-through label, not an airflow glyph.
- Reduced motion: the overlay has no animation; it changes per step.
- Legend: one line under `FlowLegend`: "Branch colour: return minus
  supply. Branch width: the board's watts. Rings: one NVLink domain."

## Implementation steps

1. Write `heatGlyphs.ts` with Vitest cases on steps 3, 5, 6, 7 and 9:
   strokes for 80, 3,980, 4,180, 4,480 and 8,330 W; tints at 0.1, 4.9,
   5.2, 5.5 and 10.3 °C; 0 rings before step 6 and 4 (badge "× 9")
   from step 6; 0 ticks before step 7 and 4 from step 7; air fill 0 on
   every step.
2. Add a backend test that every drawn board's `branch-<board>` region
   (kind `coldplate`) shares its board id with exactly four `gpu` regions (so the rings can be built
   from the anatomy alone), next to `tests/test_anatomy.py`.
3. Add `HeatOverlay` and its legend line, light and dark themes.
4. Add the overlay to `frontend/smoke.json` and check the tour's camera
   steps still frame the boards.

## Acceptance criteria

- The overlay reads only `coolantRiseC`, `itWatts`, `airWatts`,
  `domainsFused` and `fabricUp` from the trace and the anatomy's regions.
- Vitest pins the five steps above; the air chute's fill is 0 on all ten
  steps.
- No ring ever encloses GPUs from two boards.
- Golden trace digest unchanged (no backend trace change).
- Labels pass the repo's SVG contrast check in both themes.

## Effort estimate with reasoning

M: one pure helper with tests, one overlay component and one anatomy
test. The geometry is already in the anatomy, so most of the time goes
to making the strokes, tints and rings legible at the default zoom.

## Risks

- The badge must not suggest the drawn boards are the only ones; the
  copy says the four drawn boards stand for the rack's 36, as the
  anatomy's own comment does.
- The tint is the same on every branch because the flow splits evenly.
  That is honest for this engine; if a later item adds branch
  resistance (as DCI-205 does for SN6600), the tint becomes per branch
  with no change to the helper.

## Status history

- 2026-12-11: Proposed (16:00 ET slot). `DellPowerEdgeXE8812` README,
  `engine.py`, `viz.py`, `RackView.tsx` and `App.tsx` read on
  `add-ai-factory-twins` 5a22ed8; every figure from running the unchanged
  engine. First visual item for XE8812.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
