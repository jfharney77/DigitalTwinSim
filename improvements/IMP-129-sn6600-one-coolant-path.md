# IMP-129 DellPowerSwitchSN6600: send the return manifold's coolant to the CDU, and move the dots onto the pipes

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** `DellPowerSwitchSN6600/frontend`, `DellPowerSwitchSN6600/backend/app/anatomy.py`

## Problem
The map draws the loop twice and the two disagree. In `RackView.tsx` a static warm line runs from the return manifold straight down to the "Facility water" block. In `backend/app/anatomy.py` the moving `return` path goes from the same manifold to the coolant distribution unit. The second is right: the CDU's own description says it passes heat to facility water without the two liquids meeting. Both are visible in `e2e/artifacts/DellPowerSwitchSN6600/step-7.png`.

The branches split too. Static stubs enter and leave each switch at mid-height, while the `branch-*` flow paths run along each switch's bottom edge (`r.y + r.h`), so the dots slide along the gaps between switches. Every dot is the same cold blue, including those on the return.

## Proposed change
One geometry, owned by `flow_paths`. Each branch enters the switch at mid-height, passes through it and leaves at mid-height, interrupted under the label so the name stays readable. The return goes manifold to CDU and nowhere else. The CDU-to-facility line stays as a separate short link, labelled "heat only", since no rack coolant crosses it.

Colour the loop in two halves: cold up to the switch, warm after it. Carry the same difference in shape, round dots on the supply half and short dashes on the return half.

## Implementation steps
1. Change the `branch-*` points to the switch mid-line and split each into a supply and a return path.
2. In `RackView.tsx`, draw the static pipes from `anatomy.flowPaths` and delete the manifold-to-facility line.
3. Keep the standing-coolant style for the "Pumps stop" scenario on the new lines.
4. Add a backend test that no coolant path ends on `facility`.

## Acceptance criteria
- Every static coolant line coincides with a flow path.
- No coolant path touches the `facility` region.
- No dot passes over a switch's label text.
- `e2e/run_check.sh flowpath DellPowerSwitchSN6600` and `scripts/smoke.sh DellPowerSwitchSN6600` pass; the golden digest is accepted with the reason.

## Risks
`FlowLayer` may support one marker shape only; I did not check, and if so the shape cue moves to the static line's dash. The starved-switch scenario would still show switch 5's dots like its neighbours', because the trace has one rack-wide `flowLpm`; a per-branch rate is a separate change.
