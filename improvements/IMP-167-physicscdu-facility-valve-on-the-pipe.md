# IMP-167 PhysicsCDU: draw the facility valve on its pipe, opening and hitting its stop

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `PhysicsCDU/frontend/src/components/LoopView.tsx`, its tests

## Problem
The controller holds the coolant temperature with one moving part: the facility-water valve. The trace carries its position in `facValvePct`, its limit in `facFlowCapPct`, and `facValveSaturated` when it can open no further. Once that flag is set the valve has nothing left to give, and the rack must run hotter or cap its power. The map draws no valve. `LoopView.tsx` draws the facility loop as two dashed lines at fixed height and takes its animation speed from `pumpSpeedPct`, which is the rack pumps, for both loops. So in `e2e/artifacts/PhysicsCDU/scenario-warm-water-day.png` the facility side gives no sign that it is the thing responding, and the moving dashes would be wrong if the two loops ever differed.

## Proposed change
Draw a valve in the empty space between the facility supply and return pipes (x 12 to 27, y 23 to 31). It is a short pipe section with a gate. The opening is proportional to `facValvePct` on a fixed 0 to 100% of design flow, and the stop is a tick at `facFlowCapPct`, which falls to 17% in the warm-water-day run. The label reads "valve 64%". When `facValveSaturated` is true the gate sits on the stop and the label becomes "wide open".

The facility dashes take their speed class from the valve position instead of the rack pumps.

## Implementation steps
1. Add a pure `valveGlyph(pct, capPct, box)` helper.
2. Draw it beside the facility pipes, joined to the supply pipe by a short stem.
3. Split `flowClass` into one class per loop.
4. Add the valve reading to the accessible description of the facility supply region.
5. Add unit tests for closed, half open, at the cap, and a reduced cap.

## Acceptance criteria
- Gate opening is proportional to `facValvePct`, and the stop tick sits at `facFlowCapPct` on the same scale.
- "wide open" appears on exactly the ticks where `facValveSaturated` is true.
- A change in rack pump speed alone leaves the facility dashes' speed unchanged.
- The ride-through gauge (y 41 to 58 on the left) and the valve do not overlap in the chillers-stop scenarios.
- `scripts/smoke.sh PhysicsCDU` and its `reduced_motion` check pass; no golden changes.

## Risks
`facValvePct` is a share of design flow, not a stem angle; the label should say "flow" if reviewers read it as a position. With the chillers stopped the valve can be open while the water no longer cools, so the facility block's existing state must stay visible beside it.
