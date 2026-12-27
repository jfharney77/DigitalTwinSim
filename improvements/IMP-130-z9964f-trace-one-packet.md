# IMP-130 DellPowerSwitchZ9964F: trace one packet across both designs: three numbered switches here, five through the tier that is not built

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerSwitchZ9964F/frontend`

## Problem
The signature is "two tiers, not three", and what a third tier costs each packet is two more switches. In `e2e/artifacts/DellPowerSwitchZ9964F/step-8.png` every block is outlined and 32 identical lines join them, while "max switch hops 3 against 5" sits in the telemetry table. The last step says "any endpoint to any other in three hops" and no route is drawn. `FabricView.tsx` gives the unbuilt tier four short dashed stubs that lead to it and stop. `maxHops` and `cfMaxHops` are on every step from 5.

## Proposed change
From the step where the fabric exists, draw one route from GPU pod 1 to GPU pod 8 over the mesh, as a heavier solid line: pod 1, leaf 1, spine 2, leaf 8, pod 8. Number the switches it passes 1, 2, 3 with small discs at their edges.

When `cfTiers` becomes 3 (step 7), add a second route, dashed, for the lower-radix design: leaf 1, spine 1, up into the dotted third tier, down to spine 4, leaf 8. Its discs are hollow squares numbered 1 to 5. A caption inside the ghost tier's row gap reads "3 switches here, 5 with a third tier". Dim the rest of the mesh slightly while a route is shown.

The route is a figure of the hop count, not a routing decision, and its title says "one of many equal routes".

## Implementation steps
1. Add a pure helper that returns the two routes and their switch order from the region list, `maxHops` and `cfMaxHops`.
2. Draw them above the mesh and below the blocks, offset so the two do not overlap between leaf and spine.
3. Show both on the tour's `two-tiers-not-three` stop through the same props.
4. Unit-test the disc counts against the trace.

## Acceptance criteria
- Solid discs equal `maxHops` and hollow squares equal `cfMaxHops` on every step that shows them.
- No dashed route while `cfTiers` is 2.
- Discs clear every block label.
- The compare view still draws its own design; `scripts/smoke.sh DellPowerSwitchZ9964F` passes.

## Risks
In a 256-port design the lower switches would be other, smaller ones, so the dashed route borrows boxes that are not its own. The caption must say it is drawn over this fabric for comparison. At steps 5 and 6 both designs need three hops, so only one route is shown.
