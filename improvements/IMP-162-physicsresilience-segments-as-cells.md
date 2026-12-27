# IMP-162 PhysicsResilience: draw segments as cells an intruder can or cannot cross, instead of painting safeguards red

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `PhysicsResilience/frontend/src/components/ResilienceView.tsx`, its tests

## Problem
`e2e/artifacts/PhysicsResilience/root.png` shows a healthy estate at hour 12, 0% corrupted, with a solid red "Segments" block. `backend/app/engine.py` (around line 604) sets that block to `100 / microseg_segments`, so any run with one segment is red from the first tick, under a legend that ends "corrupt / saturated". Two more blocks have the same trouble. `policy` is the number of checks times ten, so more checking looks worse. `responder` reaches 100, full red, at the moment the incident is contained. The `caption()` helper has no case for `identity`, `segments` or `policy`, so they fall back to a bare percentage or, in the narrow blocks, no figure. Micro-segmentation is the lesson of the Fort Zero scenarios and the map shows it as an alarm.

## Proposed change
Draw the Segments block as a grid of equal cells, one per configured segment, with walls between them. Before a compromise the cells are plain. While identities are hostile, one cell carries a cross, and the caption reads "1 of 5 segments, 2 assets reachable" from `reachableAssets`. With one segment there is one big cell, which says "flat network" without any red.

`policy` becomes a neutral block reading "N checks per session". `responder` keeps its words and shows a tick when contained, in the neutral fill.

## Implementation steps
1. Pass the run's `microsegSegments` and `architecture` into the view as props; the trace does not carry them.
2. Add a pure `segmentCells(n, box)` layout helper, with a limit of 20 to match the config.
3. Add the three `caption()` cases and take the three blocks off `loadColor`.
4. Update the accessible descriptions and the legend.
5. Add unit tests for 1, 5 and 20 cells.

## Acceptance criteria
- With no incident, the Segments, Policy checks and Response blocks are never red in any preset.
- The number of cells equals the configured segment count.
- The reachable figure equals `reachableAssets` on every tick.
- Contained and alerted differ by shape.
- `scripts/smoke.sh PhysicsResilience` and `scripts/test_frontends.sh` pass; no golden changes.

## Risks
The trace gives one reachable total, not which segments are reached, so only one cell may be marked; marking more would invent a path. The perimeter architecture ignores the segment count in the engine, so the caption there should say the walls are not enforced. DCI-056's copy shelves and gate share this file and must not move.
