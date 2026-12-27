# DCI-007 Per-node fill gauges in the PowerScale cluster view

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

Draw a small fill gauge on every node in the PowerScale cluster view, so the
learner watches data pour in evenly, sees new nodes arrive empty, and then sees
AutoBalance level them out. Today the twin tells this story in words and one
cluster-wide percentage.

## Motivation

The PowerScale twin's whole lesson is that growth is adding a node and the
cluster rebalances itself. The rebalance is the moment that proves it, and it is
invisible: `used_percent` is one number for the whole cluster. Per-node gauges
make "two new empty nodes, then everyone at the same level" something you see.

## Current state

- `DellPowerScale/backend/app/engine.py`: phases include `fill`, `addnode` and
  `rebalance` over `node-1` to `node-6` (four initial, two added).
- `DellPowerScale/backend/app/models.py`: `NamespaceState` carries
  `capacity_tb` and `used_percent` for the cluster only.
- `DellPowerScale/frontend/src/components/ClusterView.tsx` (244 lines): colours
  regions by kind and active state; no per-node quantity.
- `DellPowerScaleCybersecurity` and `DellPowerScaleMetadataIQ` reuse the F600
  map and could adopt the gauge later.

## Proposed design

- **Backend:** add `node_used_tb: dict[str, float]` (camelCase
  `nodeUsedTb`) to `NamespaceState`. During `fill`, data spreads evenly over
  live nodes; at `addnode`, new nodes read 0; during `rebalance`, each state
  moves a fixed fraction of the imbalance toward the mean.
- **Invariant:** the sum of `node_used_tb` equals cluster used TB in every
  state; rebalance never raises the spread between fullest and emptiest node.
- **Frontend:** a vertical bar inside each node rectangle filled to that node's
  percentage, using the shared palette tokens. Label on hover. A faint line at
  the cluster mean helps the eye during rebalance.

## Implementation steps

1. Add the field and per-phase arithmetic in the engine; tests for the two
   invariants.
2. Check the camelCase key against `frontend/src/types.ts` by hand.
3. Draw the gauges in `ClusterView.tsx` after the in-flight Visual set lands
   (twin `frontend/src/` is in its no-touch zone).
4. Keyboard and screen-reader text per spec 17's `MapFrame` pattern.

## Acceptance criteria

- Sum invariant and spread invariant pass in tests.
- At the first `addnode` state, the two new nodes show empty gauges.
- At `served`, every node is within 1 percentage point of the mean.
- With the gauges hidden, the view renders as before.

## Effort estimate with reasoning

M (2 to 6 hours). One state field, simple per-phase arithmetic, and a small SVG
addition to an existing view.

## Risks

- Touches a twin frontend the in-flight Visual work is editing. Sequence after
  it.
- If DCI-006 lands first, gauges should show pools too; design the field to
  key by node id so it extends cleanly.

## Status history

- 2026-12-04: Proposed. Rebuilt from a scheduled run that could not save its
  files.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted. It edited `DellPowerScale/frontend/src/components/ClusterView.tsx` (shared palette, accessible map); build the gauges on that version.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerScale/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built.
