# IMP-126 DellPowerScaleF910: show the directory's 90 TB leaving one pool and arriving in the other, inside the nodes

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerScaleF910/frontend`

## Problem
Three things happen in this twin: a pool forms, a policy names it, and 90 TB moves. The first two are drawn. For the third, `ClusterView.tsx` draws arcs between the pools while `moving` is true and nothing else. In `e2e/artifacts/DellPowerScaleF910/expand-phase-pool.png` the F600 pool is 81.4% full and the F910 pool is empty, and the two rows of node boxes look alike. The numbers exist only in the side tables. Each trace step carries `nodePools[].usedTb`, `usableTb` and `placements` (path, pool, TB).

## Proposed change
Every node in a provisioned pool gets a small horizontal meter in the empty lower part of its box. It fills to the pool's `usedPercent`, the same in every node of a pool because the stripe spreads data evenly. The fill has two parts: `/ifs/ai/training` hatched, everything else solid, each as its `placements` share of that pool's `usableTb`.

Stepping through, the F600 meters read 81%, then 60%, then 33% as the hatched part drains out, and the F910 meters go from 0 to 5% to 12% with only the hatched part arriving. The solid part never moves. One label per pool gives the figures, for example "60 of 184 TB". A node in no pool has no meter, which keeps the one-node scenario's stranded node visibly without capacity.

The map caption adds "hatched: /ifs/ai/training".

## Implementation steps
1. Add a pure helper from `nodePools` and `placements` to per-pool segment fractions.
2. Draw the meters under the node label in `ClusterView.tsx`, clear of the stripe cells below the box.
3. Put used and usable TB in each node's accessible name.
4. Unit-test the helper on both scenarios.

## Acceptance criteria
- The two segments sum to `usedTb / usableTb` for each pool on every step, within 0.1%.
- The solid segment of the F600 meter is the same on every step of the main trace.
- Unprovisioned nodes have no meter.
- `scripts/smoke.sh DellPowerScaleF910` passes; no region moves.

## Risks
A full F600 meter and a full F910 meter stand for very different capacities, because the F910 pool is four times as large. The per-pool TB label has to be there or the picture misleads. The F600 boxes are only 7 units high, so the meter must stay under about 2.
