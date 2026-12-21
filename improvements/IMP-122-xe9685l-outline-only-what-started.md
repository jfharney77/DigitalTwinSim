# IMP-122 DellPowerEdgeXE9685L: stop outlining every block at once, so the eye goes to what this step switched on

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellPowerEdgeXE9685L/frontend`

## Problem
In `e2e/artifacts/DellPowerEdgeXE9685L/phase-fuse.png`, at the NIC step, every block on the map has the same heavy yellow outline. `_state()` in `backend/app/engine.py` defines `active_regions` as every region drawing power plus the coolant bands, so the set only grows: 20 regions at `gpuinit`, then 29 at `fabric` and 29 again at `load`. `ChassisView.tsx` gives each of them the accent outline, accent label and the shared pulse. The step is about eight NICs, and the NICs look like everything else. At `fuse` and `load` nothing on the map changes at all except the coolant markers.

## Proposed change
Keep the meaning of `activeRegions` and split how it is drawn.

- **Powered:** the brighter fill, the region's own stroke colour and its own label colour. No pulse.
- **Started on this step:** the accent outline, accent label and pulse used today. This is the set in this step's `activeRegions` that was not in the previous step's.

Two steps add no region. At `fuse` the caller marks `nvswitch` and the eight GPUs, because `gpusInDomain` changed. At `load` it marks the regions whose heat side changed most visibly to the reader, the GPUs, because the step's label is about their load. The "Lit on this step" key under Blocks becomes two keys: "Drawing power: brighter" and "Started on this step: heavy outline".

`DellPowerMax/frontend/src/App.tsx` already computes a set of newly woken regions for its chassis view, so there is a pattern to follow.

## Implementation steps
1. Add a pure function `startedOn(trace, i)` returning the set difference plus the two named cases.
2. Add an optional `started` prop to `ChassisView`; when absent, draw as today (tour, anatomy and use cases).
3. Update the legend rows.
4. Unit-test `startedOn` over the whole trace.

## Acceptance criteria
- At `fabric`, exactly the eight `nic-*` regions and `extra-slots` carry the accent outline.
- At `standby`, the supplies, iDRAC and `vr-pcie` carry it and the coolant bands do not.
- Every step after `off` outlines at least one region.
- The feed-lost overlay (`FeedOverlay.tsx`) is unchanged; `scripts/smoke.sh DellPowerEdgeXE9685L` and the reduced-motion check pass.

## Risks
Stepping backwards must compare with the trace's previous step, not the last one viewed. The choice of GPUs at `load` is editorial: the trace names no region for it. The reduced-motion rule in `packages/twin-ui/src/styles/motion.css` keys on stroke width 0.5, so powered blocks need a thinner stroke.
