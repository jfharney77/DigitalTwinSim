# IMP-180 DellPERC13: make the energy pack readable when its three levels sit close together, and name the PCIe link

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellPERC13/frontend/src/components/ControllerView.tsx`, its tests

## Problem
The energy pack answers one question: is there enough stored energy to save the cache? DCI-116 drew it as a gauge, and its labels collide with its lines. The arming line and the cost of one save are 384 J and 307 J on a gauge about 9 units tall, so they are less than a text line apart. `ControllerView.tsx` hangs "arm 384 J" above one line and "one save 307 J" below the other, and runs both lines rightward under the words. In `e2e/artifacts/DellPERC13/phase-dark.png` the arm line reads as a strike-through or underline shared by two captions, and neither line clearly belongs to its label.

On the same map the link between the host and the controller is an empty green box. Its label is "PCIe x16 Gen 5", but the region is 10 by 3 units and the label rule needs a height above 3.4, so the name never appears.

## Proposed change
Keep the gauge and change how it is labelled. Each level is a short tick that ends at the gauge's right edge. From there a thin elbow leads to its own label in a column, spaced at one full line each, in the order of the levels. The text stands beside the leader, not on it. "Now" is a small triangle on the gauge with its label in the same column.

The PCIe name is written just above the link box, where the map is empty.

## Implementation steps
1. Add a pure `spreadLabels(levels, minGap, top, bottom)` helper that keeps order and spacing.
2. Replace the two long lines and the fixed label positions with ticks, leaders and the spread column.
3. Add an outside label for a `link` region that is too short for an inside one.
4. Unit-test the helper with equal levels and with the pack empty, full and partly spent.

## Acceptance criteria
- No leader or level line touches any text at any step.
- The label order matches the order of the levels on the gauge.
- Tick heights still equal the trace's joules on the gauge scale.
- "PCIe x16 Gen 5" is visible at the default zoom.
- `scripts/test_frontends.sh` and `scripts/smoke.sh DellPERC13` pass; no golden changes.

## Risks
The block is 11 units tall and holds its name plus three labels, so the text stays near size 1.4. The "aged" label lives to the left of the block and keeps its place. The outside PCIe label must be dimmed with its region in the tour. DCI-116 tests may read the existing `data-` attributes; keep them.
