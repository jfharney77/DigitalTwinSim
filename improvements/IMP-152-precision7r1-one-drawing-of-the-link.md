# IMP-152 DellProPrecision7R1: draw each flow on the link once, and draw the cut when the link drops

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellProPrecision7R1/frontend`, flow points in `backend/app/anatomy.py`

## Problem
Two flows cross the link and the map draws them twice. In `e2e/artifacts/DellProPrecision7R1/step-6.png` green marker paths run from the keyboard and from the desk client across the link. Below them, a yellow dashed arrow "input" and a heavy yellow arrow "pixels" cross it again, beginning beside "Where a tower would stand", the block that exists to show nothing is there. `StackView.tsx` draws the arrows at 80% and 90% of the link's height; the flow layer draws the others from `flowPaths`. Both arrow labels sit on top of the green link block.

When the link drops, everything vanishes. `linkUp`, `interactivePausedSeconds` (90) and `jobProgressPercent` (55, then 60) explain that moment and none is on the map.

## Proposed change
Keep one drawing: the `flowPaths` routes. Remove the two arrows. Give each route an arrowhead and a caption in the clear gap beside the link, "input, 2 kb/s" and "pixels, 6 Mb/s", with the pixel line heavier.

At the drop, both routes stay as dashed grey lines with a visible gap in the middle of the link block and the words "link down, 90 s". The monitor block shows "last frame, frozen", because `deskFrameMb` is still held. The GPU block carries a progress line that is at 55% during the drop and 60% on return, so the job can be seen moving while the desk is cut off.

## Implementation steps
1. Delete the `link-flow` group in `StackView.tsx` and take static route geometry from `anatomy.flowPaths`.
2. Add optional props for `linkUp`, `interactivePausedSeconds`, `sessionStatus`, `deskFrameMb` and `jobProgressPercent`.
3. Draw the gap only when `sessionStatus` is "disconnected"; before sign-in and after sign-out the routes are absent.
4. Draw the progress line on `gpu` when progress is above 0.

## Acceptance criteria
- Exactly two routes cross the link on every step with `linkUp` true.
- No caption overlaps a region's label or fill.
- The drop step shows a break, a frozen picture and a job percentage at once.
- `e2e/run_check.sh flowpath DellProPrecision7R1` and the smoke run pass.

## Risks
Line weight must not imply scale, since 2 kb/s and 6 Mb/s differ by 3,000 times; the caption gives the numbers. A tour caption or test may mention the arrows, so search for `link-flow` first. I read the drop step in the trace, not in a screenshot.
