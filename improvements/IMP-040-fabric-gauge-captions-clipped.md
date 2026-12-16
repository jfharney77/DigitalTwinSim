# IMP-040 PhysicsFabric's gauge captions are clipped away; restore them and print the limits

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S (<2 h)
- **Scope:** PhysicsFabric, PhysicsClient, PhysicsCompute, PhysicsData, PhysicsFleet, PhysicsLifecycle, PhysicsResilience, PhysicsStorage (Gauge.tsx)

## Problem
`PhysicsFabric/frontend/src/components/Gauge.tsx` line 62 sets `viewBox="0 0 120 78"`, while the caption is drawn at `y = CY + 25` with `CY = 58`, that is 83, outside the box. The two dials in `e2e/artifacts/PhysicsFabric/labs.png` show "63%" and "100%" with no name, so the reader cannot tell "worst link" from "delivered". The other copies I checked (Data, Fleet) use a height of 88. All eight apps draw coloured bands with no number saying where amber or red begins.

## Proposed change
- Fabric: a viewBox tall enough for the caption.
- Every gauge: a small number outside the arc at each band boundary (70, 90 on worst link), and the max at the right end.
- The dial gets a text alternative stating value, caption and which band it is in ("worst link 63 percent, normal").
- Band names appear as a word under the value only when outside the normal band ("high", "over").

## Implementation steps
1. Fix the viewBox in PhysicsFabric.
2. Move the shared gauge into `packages/twin-ui` (the Client, Compute, Data, Lifecycle, Resilience and Storage copies are byte-identical), with Fabric's and Fleet's differences as props.
3. Add boundary labels and the aria label.
4. Replace the eight local files with the import and rebuild.

## Acceptance criteria
- A test asserts every text element's y lies inside the viewBox.
- PhysicsFabric shows "worst link" and "delivered" under their values.
- Each band boundary is printed.

## Risks
Boundary labels can collide when two limits are close (99 and 100 on "delivered"); drop the lower-priority label when they would overlap.
