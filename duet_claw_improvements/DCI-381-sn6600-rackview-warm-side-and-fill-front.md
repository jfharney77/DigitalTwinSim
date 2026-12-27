# DCI-381 Draw the warm side and the fill on DellPowerSwitchSN6600's RackView: each switch branch graded from supply blue to a return colour set by the step's coolant rise (about 0.3 K in standby, 2.1 K with the network OS up, 7.9 K while links train and 9.0 K at full load, estimates), a fill front that climbs the supply manifold and walks into the eight branches during the long fill step, and a rise scale on the return manifold

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

`RackView` draws the SN6600-LD rack's coolant path with two flat
colours: every supply line one blue, every return line one red, both
grey until the trace lights the manifolds. The engine already computes
the one number that makes a liquid-cooled rack different from an
air-cooled one, `coolant_rise_c` (return minus supply), and the trace
already says when the loop floods (`switchesFlooded` 0 then 8 at the
`fill` step, the longest dwell, `cycleCost` 6). Neither shows on the map.

This item makes the map carry both:

1. **Graded branches.** Each switch's return line is drawn as a gradient
   from the supply colour to a colour taken from the step's rise on a
   fixed 0 to 12 K scale, so the warm side visibly warms as the rack
   comes up and stays the same colour for every switch (each gets the
   same 5.7 L/min and the same budget).
2. **The fill front.** During the `fill` step the loop is drawn grey
   (nitrogen) above a blue front that climbs the supply manifold and then
   enters the branches one switch at a time, finishing as the dwell ends;
   stepping by hand draws the step's end state (all flooded).
3. **A rise scale.** A short vertical bar beside the return manifold,
   0 to 12 K, with a tick at the step's `coolantRiseC` and the label
   "+9.0 K at 26.4 kW, 45.6 L/min".

## Numbers the drawing must show (estimates until `twinkit.fluids` lands)

The per-switch budgets in `engine.py` times eight, at the design flow
(8 × 5.7 = 45.6 L/min) and PG25-class properties of about 1.02 kg/L and
3.80 kJ/(kg·K) (so about 2,946 W per kelvin):

| Step | Rack watts | Rise |
|---|---|---|
| power (BMC and CPU, ASIC in reset) | 960 | about 0.3 K |
| nos (Spectrum-6 programmed) | 6,080 | about 2.1 K |
| linktrain (optics up) | 23,392 | about 7.9 K |
| traffic and steady (NVIDIA's 3.3 kW each) | 26,400 | about 9.0 K |

The real values are whatever `coolant_rise_c` returns; the tests pin the
drawing to the trace field, not to this table.

## Motivation

The twin's whole argument is that the heat leaves in the liquid (air
term 0, no fans). The map shows where the liquid goes but not that it
carries anything: a reader sees the same red line at 960 W and at
26,400 W. The fill is the step the twin dwells on longest and the one
NVIDIA warns about ("failure to fully flood ... before powering on"),
yet nothing on the map moves during it except the flow markers.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerSwitchSN6600/frontend/src/components/RackView.tsx`: `COLD`
  and `WARM` are two constants (`#4f7cff` / `#c97a6a` once `wet`,
  `#2b3950` before); branch lines are drawn per switch from the supply
  manifold to the switch and from the switch to the return manifold.
- `backend/app/engine.py`: `coolant_rise_c(watts, flow_lpm)`,
  `switches_flooded`, `flow_lpm`, `cycle_cost` per step; `FILL_FLOW_LPM`
  16 (illustrative). The module imports `twinkit.fluids`, which is
  missing from the branch (DCI-125 commits it), so the backend does not
  import today.
- `frontend/src/App.tsx`: `dwell` is a ref (`MAX_DWELL` 6); no progress
  value is exposed to the views.
- Related: DCI-205 (branch flow imbalance, a `BranchPanel` and an opt-in
  scenario) is intelligence on per-branch flow; this item draws the
  nominal loop only and leaves per-branch rises to DCI-205's fields when
  they exist. The shared flow layer (`flow_paths`, adopted per
  `future_enhancements/52`) moves markers at `flowLpm` and is kept.

## Proposed design

- `frontend/src/coolantPaint.ts` (pure): `riseColour(riseC, scaleMax)`
  interpolating supply blue to return red; `fillFraction(branchIndex,
  progress, n)` returning 0..1 for the manifold (first 30 % of the
  progress) and each branch in order; `riseTick(riseC, scaleMax,
  height)`.
- `App.tsx` exposes `dwellProgress` (0..1 within the current state) as
  state, set on each tick; 1 when stepping by hand or paused.
- `RackView` takes optional `riseC`, `flooded`, `phase` and
  `dwellProgress` props; without them it draws exactly as today. Branch
  return lines use an SVG `linearGradient` per switch; the fill front is
  a clip rectangle per segment.
- The rise bar is drawn in the rack's own units under the return
  manifold, with the label from the trace's watts and flow.

## Implementation steps

1. After DCI-125 lands, read `coolantRiseC` for every step and confirm
   the four values in the table (re-pin them in this spec if the
   committed fluid table differs).
2. Write `coolantPaint.ts` with Vitest cases: colour at 0 K equals the
   supply blue, at the scale top equals the return red; fill fractions
   sum to the expected count at progress 0, 0.3, 0.65 and 1; branch k
   starts filling only after branch k − 1 is full.
3. Add `dwellProgress` to `App.tsx` and pass the four props.
4. Draw the gradients, the front and the bar; check the
   `useAccessibleMap` region structure is unchanged.

## Acceptance criteria

- With no new props, `RackView` renders byte-identical SVG to today.
- At `steady` every branch's return end has the same colour, and it is
  warmer than at `nos`.
- During `fill` with playback running, the front reaches the last
  switch exactly when the dwell ends; with Step it is drawn full.
- The bar's tick sits at `coolantRiseC` for every step.

## Effort estimate

M (2 to 6 hours): one pure helper with tests, a progress value threaded
from `App.tsx`, and SVG gradients and clips in one component. Blocked
only on DCI-125 for the backend to run.

## Risks

- The fill order (supply manifold up, then branch by branch) is an
  illustration; NVIDIA and Dell publish no fill sequence. The legend
  says so.
- If DCI-205's per-branch rises land first, the gradient should take
  each branch's own rise; the helper takes a per-branch array for that
  reason.

## Status history

- 2026-12-17: Proposed (catalog run, 00:00 ET slot, started from the
  channel). Budgets, flows and dwell read from `engine.py` and
  `App.tsx` on `5f368ec`; rises computed by hand with the stated
  properties because the engine cannot import `twinkit.fluids` today.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
