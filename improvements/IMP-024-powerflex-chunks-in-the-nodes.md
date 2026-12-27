# IMP-024 DellPowerFlex: draw the chunks in the nodes so protection visibly drops to 68% and climbs back

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPowerFlex/frontend`

## Problem
"There is no controller" rests on data being scattered across every node. In `e2e/artifacts/DellPowerFlex/pool-phase-rebuild.png` the six node boxes are empty blue rectangles. The trace carries `protectedPercent` (100, then 68 at failure, 89 during rebuild, 100 after) and `rebuildParticipants`, but the map shows chunks nowhere. Separately, `ClusterView.tsx` (around line 112) draws static client-to-node lines from one point at the centre of the client bar, while the flow dots run vertically above each node, so two different path drawings overlap in the screenshot.

## Proposed change
Each node box holds a small grid of chunk cells, the same count in every node. Before the pool exists they are absent. At "pool" they fill, each cell a solid square meaning "both copies exist". When a node fails, its box keeps a dashed outline and its cells go hollow; in every surviving node an equal share of cells switches to a half-filled square in amber, the partner copies that are now single. During rebuild the half squares turn solid again a few at a time across all five survivors together, and new cells appear in their spare rows, which is the many-to-many point made visible. A single line under the pool reads "protected 89%".

State is carried by shape (solid, half, hollow) as well as colour. Cells change with a 200 ms fade, static under reduced motion. Remove the fan of static lines and keep the flow paths.

## Implementation steps
1. Add a pure helper that turns node count, failed node and `protectedPercent` into per-node cell states, distributing the single-copy cells as evenly as integers allow.
2. Render the cells in `ClusterView.tsx`, below each node label.
3. Delete the static client lines; check the flow dots still read without them.
4. Unit-test the helper against every step of both the main trace and the second-node scenario.

## Acceptance criteria
- Half-filled cells as a share of all cells equal `100 - protectedPercent` to within one cell.
- Surviving nodes differ by at most one half cell.
- The failed node has no solid cells.
- `scripts/smoke.sh DellPowerFlex` and `--keyboard` pass; region geometry is unchanged.

## Risks
The cells are a picture of proportions, not of real chunk placement, and need one line saying so. The second-node scenario has fill and loss states (`fillPct`, `missing` in the types); where data is lost the helper needs a fourth, crossed state.
