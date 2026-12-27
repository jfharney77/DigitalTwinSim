# IMP-034 DellPowerSwitchSN6000: one set of leaf-to-spine lines, routed clear of the optics and rack labels

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPowerSwitchSN6000/frontend`, `DellPowerSwitchSN6000/backend/app/anatomy.py`

## Problem
The fabric map draws its links twice, in two different places. `FabricView.tsx` (around line 172) draws a static mesh from each leaf's top centre to each spine's bottom centre. `_flow_paths()` in `anatomy.py` (around line 455) draws the moving links from points one and two thirds along each leaf to four spread points on each spine. In `e2e/artifacts/DellPowerSwitchSN6000/fabric-step-last.png` both are visible: a thin fan and a thick crisscross, both running across the "Optics" block, so eight real uplinks look like sixteen or more. The leaf-to-rack flow segment also ends at `rack.y + 3`, inside the rack box, and runs through the words "GPU rack 1" to "GPU rack 4".

## Proposed change
Exactly eight uplinks, one geometry. The static wire and the moving dots use the same points. Each uplink leaves the leaf top, runs straight to the lower edge of the optics block, continues inside it as a thin, low-contrast segment below the label baseline, and lands on the spine. Links to spine 1 and spine 2 leave from the left and right of each leaf, with a small gap where two cross so they can be traced. Rack segments stop at the rack's top edge, above the label.

The busiest-link highlight and the sick-link drawing sit on this same geometry, so "BUSIEST 98%" lies on a line the reader has been watching. Behaviour under reduced motion is whatever `FlowLayer` already does.

## Implementation steps
1. In `_flow_paths()`, end rack segments at the rack's top edge and keep it as the only source of link geometry.
2. In `FabricView.tsx`, draw the static wires and the hot and sick overlays from `anatomy.flowPaths` instead of recomputing from region centres.
3. Move the optics label to the upper part of its block if the lines still cross it.
4. Add a backend test on the path points.

## Acceptance criteria
- Every static uplink coincides with its flow path (same endpoints).
- No path segment crosses the text line of a rack, leaf, spine or optics label.
- The hot and gray-link scenarios highlight the intended leaf and spine pair.
- `e2e/run_check.sh flowpath DellPowerSwitchSN6000` and `scripts/smoke.sh DellPowerSwitchSN6000` pass; golden digest updated.

## Risks
The pause-storm scenario marks paused links; check it reads `paths` the same way after the change. A test may pin the current point coordinates.
