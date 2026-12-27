# DCI-241 Draw the grid-loss test on DellPowerEdgeXE7740's ChassisView: each GPU-zone supply as a bar marked with its 3,200 W rating and the 2,900 W notch at 208 V, coloured by grid, and two "if this grid is lost" bars against the zone load, so the eight-card build's 1,440, 540 and −2,360 W and the sixteen-card build's 5,040, 4,140 and 1,240 W read off the drawing

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The XE7740 twin's whole argument is a power budget: the same chassis,
supplies, line voltage and failure leave the eight double-wide cards
2,360 W short of riding through the loss of a grid, and the sixteen
single-wide cards 1,240 W to spare. Today `ChassisView` shows that only as
lit and failed regions (a failed supply gets a red stroke); the numbers
live in `PowerOnCounters`. A reader sees *that* psu-3 failed but not *why*
it matters, because the drawing never shows which supplies belong to which
grid or how the smaller grid compares with the load.

This item draws the budget on the map:

1. **Supply bars.** Each of the six GPU-zone supplies (psu-3 to psu-8)
   gets a thin vertical bar inside its region, filled to its rating:
   full height at 3,200 W, with a notch at 2,900 W and the top 300 W
   hatched away on the `derate`, `rederate` and fail steps. Grid A
   supplies (psu-3, 5, 7) and grid B supplies (psu-4, 6, 8) take two
   outline styles (solid and dashed), not two new colours, so the
   palette stays the shared one.
2. **Grid-loss pair.** Beside the supply column, two horizontal bars:
   "lose grid A" (what grid B alone delivers) and "lose grid B" (what grid
   A alone delivers), with the GPU-zone load as one vertical line across
   both. The shorter bar is the guaranteed watts; the gap between its end
   and the load line is the headroom, shaded as spare when the bar passes
   the line and as shortfall when it stops short.
3. **The two numbers that matter** printed at the end of the shorter bar:
   headroom in watts and the needed-supply count (`gpuZonePsusNeeded`).

Worked from the twin's README and engine constants (every figure is a
nameplate budget, as the twin says):

| Step | Population | Line | Live A / B | Grid A W | Grid B W | Load W | Headroom W |
|---|---|---|---|---|---|---|---|
| load | 8 × 600 W | 230 V | 3 / 3 | 9,600 | 9,600 | 8,160 | 1,440 |
| derate | 8 × 600 W | 208 V | 3 / 3 | 8,700 | 8,700 | 8,160 | 540 |
| psufail | 8 × 600 W | 208 V | 2 / 3 | 5,800 | 8,700 | 8,160 | −2,360 |
| reload | 16 × 75 W | 230 V | 3 / 3 | 9,600 | 9,600 | 4,560 | 5,040 |
| rederate | 16 × 75 W | 208 V | 3 / 3 | 8,700 | 8,700 | 4,560 | 4,140 |
| refail | 16 × 75 W | 208 V | 2 / 3 | 5,800 | 8,700 | 4,560 | 1,240 |

(psu-3, on grid A, is the supply that fails: `FAILED_PSU = "psu-3"`,
`GRID_A = ("psu-1", "psu-3", "psu-5", "psu-7")`.)

## Motivation

- The twin's signature claim (`same-box-a-quarter-of-the-watts`) is a
  comparison of two bars against one line. Drawing it removes the need
  to read four counters and subtract.
- A/B grid redundancy is the idea most readers miss: one failed supply
  out of six looks harmless until you see that it halves one grid, and
  the guarantee is the *smaller* grid, not the total.
- The derate step's lesson (300 W gone from every supply, no failure)
  becomes a visible notch on six bars at once.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeXE7740/frontend/src/components/ChassisView.tsx`: a
  data-driven floorplan; props `active`, `failed` (a red
  `FAILED_STROKE = "#ff8a80"`), `selected`, tour `camera` and
  `regionLook`. No per-supply value is drawn.
- `DellPowerEdgeXE7740/backend/app/models.py::PowerOnState` carries
  `psuWatts`, `deratingPerPsuWatts`, `gpuZonePsusLive`,
  `gpuZoneCapacityWatts`, `gpuZoneGuaranteedWatts`,
  `gpuZoneHeadroomWatts`, `gpuZoneLoadWatts`, `gpuZonePsusNeeded`,
  `failedRegions`. It does not carry each grid's live watts.
- `DellPowerEdgeXE7740/backend/app/engine.py`: `GRID_A`, `GRID_B`,
  `GPU_ZONE_PSUS`, `guaranteed_watts(policy, live_a, live_b, psu_watts)`;
  `budget()` counts `gpu_a` and `gpu_b` (live GPU-zone supplies per grid)
  and then drops them; the `Budget` tuple has no per-grid field.
- `PowerOnCounters.tsx` shows the totals as text.

## Proposed design

1. **Two new state fields** (engine, pure): `gpuZoneGridAWatts` and
   `gpuZoneGridBWatts`, each `live supplies of that grid in the GPU zone
   × psuWatts`, 0 while unpowered. Invariant: under the `ab-grid` policy
   `min(gridA, gridB) == gpuZoneGuaranteedWatts` on every step.
2. **`frontend/src/gridBars.ts`** (pure): `supplyBars(state, anatomy)`
   returning, per GPU-zone supply, `{id, grid, ratedW, liveW, failed}`;
   and `gridLoss(state)` returning the two bars, the load line, the
   shorter bar's id, the headroom and `spare | short`.
3. **`ChassisView`** draws the supply bars inside each supply region
   (clipped to it) and the grid-loss pair in a strip below the chassis
   outline, both from those helpers. A new optional prop `budget`
   (the helpers' output) keeps the anatomy page unchanged when absent.
4. **Accessibility:** the strip carries an `aria-label` that reads the
   sentence ("If grid A is lost, 5,800 W against an 8,160 W load: 2,360 W
   short"), and the pan-zoom camera includes the strip.

## Implementation steps

1. Add the two fields to `Budget` in `engine.budget()` from the
   `gpu_a` and `gpu_b` counts it already computes (they reach the state
   through `_state`'s `**b._asdict()`); re-pin `tests/golden.json`; add the min-equals-
   guaranteed invariant and a test that the fields are equal except on
   the two fail steps.
2. Write `gridBars.ts` with Vitest cases on all six rows of the table
   above (including which bar is shorter and the sign of the headroom).
3. Draw the bars and the strip in `ChassisView.tsx`; pass `budget` from
   `App.tsx` on the trace page only.
4. Update the `one-supply-fails` and `same-box-a-quarter-of-the-watts`
   tour beats to point at the strip, and the README's figures list.
5. Smoke: `scripts/smoke.sh DellPowerEdgeXE7740` at the six steps.

## Acceptance criteria

- On every powered step the six supply bars show the step's rating,
  the fail steps show psu-3 empty, and the derate notch appears on
  `derate`, `psufail`, `rederate` and `refail` only.
- The grid-loss strip reproduces the table's six headroom values, and
  shades shortfall only on `psufail`.
- The anatomy page (no `budget` prop) renders exactly as before.
- Labels say "nameplate budget", matching the twin's own wording.

## Effort estimate with reasoning

M (about 4 to 5 hours): two derived fields from values the engine
already computes, one small pure helper with table tests, and SVG work
in one component that already has the supply regions and a failed
style.

## Risks

- Six bars in narrow supply regions may be too thin to read at the
  default zoom; fall back to drawing them in the strip as a column if
  a region is under a minimum width.
- The twin's other policies (`not-redundant`, `psu-redundant`) have no
  grids; the strip should show one "lose one supply" bar for
  `psu-redundant` and none for `not-redundant` rather than a misleading
  pair.
- Do not add colours outside the shared palette; grids are told apart
  by outline style.

## Status history

- 2026-12-12: Proposed (08:00 ET slot). Figures from the XE7740 README
  and `engine.py` constants on `add-ai-factory-twins` `5f368ec`; the
  table re-derives the README's six headroom values by hand.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
