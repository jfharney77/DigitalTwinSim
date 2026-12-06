# DCI-010 Air heat field and on-map throttle margins for the R760 thermal map

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

Paint the air inside the R760 thermal map, not only the parts. A smooth field
from cold inlet to hot exhaust shows where the air picks up heat and where a
dead fan leaves a hot pocket. Draw each processor's throttle margin as a ring on
the map itself, with the limits coming from the backend rather than the
frontend.

## Motivation

The thermal twin colours each component by its temperature, which is good, but
the air between them is blank, and air is the medium the lesson is about. The
throttle margins exist as bars in the instruments column, away from the parts
they describe. Putting both on the map lets the learner see cause and effect in
one place: kill a fan, watch the hot pocket form behind it, watch the CPU's ring
close.

## Current state

- `DellPowerEdgeR760Thermal/frontend/src/components/ThermalChassisView.tsx`
  (186 lines): regions coloured by temperature on a fixed 20–110 °C
  colour-blind-safe ramp (`tempColor`), airflow arrows by fan rpm, click a fan
  to kill it. Air between regions is not painted.
- `DellPowerEdgeR760Thermal/frontend/src/components/Instruments.tsx`:
  `MarginBar` shows throttle margin for CPU (limit 98 °C) and GPU (limit
  92 °C). **These limits are hard-coded in the frontend**; the backend's
  `constants.py` is the house place for such numbers.
- `SimState` already carries `inletEffectiveC`, `exhaustC`, `cpuTempC`,
  `gpuTempC`, `driveTempC` and `regionTemps`.
- Already built, so not part of this item: per-region colouring and the margin
  bars.

## Proposed design

- **Heat field:** interpolate air temperature along the front-to-back axis
  from `inletEffectiveC` to `exhaustC`, raised locally downstream of each hot
  region in proportion to its heat and lowered where airflow is strong. Render
  as a low-resolution grid (about 40 × 12 cells) under the regions with the
  same `tempColor` ramp at reduced opacity. Computed in the frontend from state
  fields only, or, better, as an `airField` grid in the backend so it stays
  testable.
- **Dead-fan pocket:** cells behind a dead fan's lane get less airflow, so they
  warm faster. The pocket follows from the model, not a special case.
- **Margin rings:** a ring around CPU and GPU regions whose arc is the remaining
  margin to the throttle limit; it turns to the warning colour inside 8 °C.
- **Limits from the backend:** expose `cpu_throttle_c` and `gpu_throttle_c`
  from `constants.py` through `/api/constants` and use them in both the bars
  and the rings.

## Implementation steps

1. Move the two limits into `constants.py` with sources; serve them.
2. Add the `airField` computation (backend preferred) with tests.
3. Render the field and rings in `ThermalChassisView.tsx` after the in-flight
   Visual set lands.
4. Accessibility: describe the hottest air cell and the tightest margin in the
   map's text alternative.

## Acceptance criteria

- No numeric throttle limit remains hard-coded in the frontend.
- The field's first column equals inlet and last column equals exhaust within
  0.5 °C in steady state.
- Killing a fan raises the field downstream of that fan's lane more than
  elsewhere.
- Rings and bars always show the same margin.
- With the field toggled off, the map renders as before.

## Effort estimate with reasoning

M (2 to 6 hours). A small grid computation, an SVG layer, and moving two
constants. The model is deliberately simple; it illustrates, it does not do
CFD.

## Risks

- A painted field can look like CFD. Label it "illustrative air temperature".
- The twin's `frontend/src/` is in the in-flight Visual set's no-touch zone.

## Status history

- 2026-12-04: Proposed. Rebuilt from a scheduled run that could not save its
  files. Narrowed after the code check: per-region colouring and margin bars
  already exist.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted. It edited `ThermalChassisView.tsx` and the twin's styles; build on that version.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerEdgeR760Thermal/backend/app/airfield.py`, `MODEL.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: "Last column equals exhaust" holds as a flow-weighted average.
