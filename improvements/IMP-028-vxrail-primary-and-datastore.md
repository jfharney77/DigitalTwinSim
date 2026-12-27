# IMP-028 DellVxRail: mark the elected primary and draw the four drive bays becoming one datastore

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellVxRail/frontend`

## Problem
The first-run story has two moments that change the machine's structure, and the map shows neither as such. At the election step the engine lights `compute-n1`, `memory-n1` and `mgmt-n1` only; nothing says "primary" or that VxRail Manager now runs there. At the vSAN step it lights the four `storage-n*` blocks, which remain four separate boxes through "Cluster online" (`e2e/artifacts/DellVxRail/firstrun-step-last.png`, `tour-signature.png` for the four identical rows). `ClusterView.tsx` draws a datastore bar only for the maintenance what-ifs (comment at line 24).

## Proposed change
From the election step onward, node 1's row gets a frame around all its blocks and a small label at its left edge, "primary · VxRail Manager". While the other three nodes boot identically before this, no row has it, so the moment lockstep breaks is visible.

At the vSAN step, a single outline is drawn around the four NVMe blocks as one tall shape, filling the gaps between them with a narrow neck, labelled vertically "one vSAN datastore". The individual bay labels remain inside it. A short connector from the primary's frame to the outline is not needed and is left out. On the last step, a few small virtual machine tiles sit across the four compute blocks, spread evenly, each with a thin line to the datastore outline, showing that any host reads the same pool.

The outline draws itself over 400 ms; under reduced motion it appears at once. Frame and outline differ in line style (solid frame, double-stroke outline) so they are not told apart by colour.

## Implementation steps
1. In `ClusterView.tsx`, derive `primary` and `pooled` from the step's phase (`primary` and later, `vsan` and later), passed in from `App.tsx`.
2. Compute both outlines from region rectangles in a pure helper.
3. Keep the maintenance-scenario gauges as they are and suppress these marks where a node is failed or absent.
4. Unit-test phase to marks.

## Acceptance criteria
- No mark before the election step; the primary frame from that step to the end.
- The datastore outline encloses exactly the four storage regions and no other region's label.
- Tour camera and region tests are unchanged.
- `scripts/smoke.sh DellVxRail` and `--keyboard` pass.

## Risks
Check the two-node and six-host what-ifs, whose node counts differ. The tour draws the map too, so confirm the marks honour `regionLook` offsets.
