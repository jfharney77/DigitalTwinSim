# IMP-138 DellCircularDesign: take the leak out from behind Reclaim, and make the three exits as wide as their kilograms

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellCircularDesign/frontend`

## Problem
The map's own caption says "THE LEAK IS DRAWN". It is drawn behind another box. Loss flows from Asset recovery (x 58) to Loss (x 4), and Reclaim (x 26 to 44) sits between them in the same row. `LoopView.tsx` draws a gentle curve between the two under the boxes, so in `e2e/artifacts/DellCircularDesign/deeplink-sort.png` the dashed line goes into Reclaim's right side and a dashed line comes out of its left. The reader learns that the recycler loses the material. The data says recovery does.

The step is "Three destinations, and one of them is a leak": 6,200 kg reused, 3,350 reclaimed, 450 lost. All three lines have the same width, and when lit they lose their arrowheads (`markerEnd` is undefined for a lit edge) and their family colours.

## Proposed change
Route the loss edge below Reclaim: out of the bottom of Asset recovery, along the empty band under the row, up into the bottom of Loss. It touches nothing on the way.

On the steps where the masses are non-zero, draw the three exits from Asset recovery with widths in proportion to `reusedKg`, `reclaimedKg` and `lostKg`, and print the kilograms beside each. At 10,000 kg to 3 units the leak is a thread about 0.14 wide, so it gets a floor of 0.3 and keeps its dash. Keep the family colour and the arrowhead on lit edges and mark "lit" with opacity and the heavier box outlines.

## Implementation steps
1. Give edges whose straight line passes through a third region a detour, computed from region boxes.
2. Pass the three masses to `LoopView` and compute widths in a pure helper.
3. Add lit variants of the arrow markers.
4. Check the tour camera on the sort stop includes the new lower route.

## Acceptance criteria
- The loss edge does not intersect `reclaim` at any point.
- Widths of the reuse and reclaim exits are in the ratio 6,200 to 3,350 within 2%.
- The printed kilograms sum to `massKg`.
- Every lit edge has an arrowhead; `scripts/smoke.sh DellCircularDesign` passes.

## Risks
The floor makes the leak look larger than it is, so the caption must say "not to scale below 1,000 kg" or similar. `reusedKg` and the others are already set at `recover`, one step before `sort`; showing them there is correct but moves the reveal earlier.
