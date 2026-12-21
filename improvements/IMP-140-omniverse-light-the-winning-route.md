# IMP-140 NvidiaOmniverse: light the route the winning value takes to the stage, and stop the weaker one where it loses

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `NvidiaOmniverse/frontend`

## Problem
The map prints each layer's opinion and the composed value, and leaves the reader to join them. All connecting lines in `StageView.tsx` are one thin dark stroke (`#2b3950`, width 0.3) on every step; only the dashed reference line changes, in opacity. In `e2e/artifacts/NvidiaOmniverse/stage-phase-resolve.png` (stepped on to the mute) the stage reads "1.5 m/s from sim.usda", and the line out of sim.usda looks the same as the line out of the muted review.usda, which is contributing nothing. Nothing distinguishes a weaker opinion that was read and lost from a layer that was never read. The trace has `winningLayer`, `opinions` with `wins`, `layersMuted` and `layersOnStage`.

## Proposed change
Three line styles, decided per layer from the trace.

- **Winner:** accent, heavier, continuous from the file through the root layer strip and Composition to the stage, with an arrowhead at the stage.
- **Shadowed:** normal weight from the file to Composition, ending there in a short flat bar. It was read and it lost.
- **Muted or not on the stage:** dashed, stopping at a gap before the root layer strip. It was not read.

Layers with no opinion on the watched value keep the thin line. When the robot's own file wins, at `reference`, the route uses the dashed reference line, drawn heavier.

From `simulate` to `resolve` to `mute` the bright route moves from row 2 to row 1 and back, and the number at its end changes with it.

## Implementation steps
1. Add a pure `routeStyle(state, layer)` helper returning `winner`, `shadowed`, `unread` or `none`.
2. Split the sublayer lines so each row can run through the root strip to Composition at its own height.
3. Draw the arrow from Composition to the stage only when `winningLayer` is set.
4. Keep the anatomy and tour views, which pass no state, as they are.

## Acceptance criteria
- Exactly one winner route whenever `winningLayer` is set, starting at that layer.
- Bars at Composition equal the number of on-stage layers with a losing opinion.
- At `mute`, review.usda's line does not reach the root strip.
- Root-layer and Composition labels stay clear of the lines; `scripts/smoke.sh NvidiaOmniverse` passes in all scenarios.

## Risks
In the variants scenario one layer can hold two opinions, and the view shows only the strongest; the bar count must use layers, not opinions. The flattened scenario has a file with no route at all, which is correct and should stay that way. Both vertical labels sit at mid-height, where row 2's line passes, so that line has to break around them.
