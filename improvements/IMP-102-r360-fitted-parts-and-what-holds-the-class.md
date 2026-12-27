# IMP-102 DellPowerEdgeR360: draw only the parts this order fits, and mark the two that hold the server to a 35 °C room

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPowerEdgeR360/frontend`, `DellPowerEdgeR360/backend/app`

## Problem
The twin says an order's parts decide which room the server may live in. The map does not change with the order. In `e2e/artifacts/DellPowerEdgeR360/step-6.png` the build has no GPU, no peripheral card and a BOSS-N1 in place of the riser, yet "NVIDIA A2 slot", "PERC slot" and "Butterfly riser" look as fitted as the processor. `ServerView.tsx` supports an `absent` set drawn dotted and faint, but the trace page in `App.tsx` never passes it.

The processor and the BOSS-N1 are the two parts that block A3 and A4. The trace gives only a count, `partsBlockingA3` = 2; the names are sentences in `build.blocking`. On the map both look like any other part, and on the heating steps the BOSS is not lit at all.

## Proposed change
Parts the order leaves out are dotted and faint, using the code that is already there.

Each part that blocks the warmer classes gets a small tag in its corner reading "holds to A2", with a notched edge so the mark does not rely on colour. It stays for the whole trace, because the rule does not lapse after the rules step. When `headroomC` goes negative, at 1.83 hours in the default build, the tag on those parts changes to "past 35 °C" and the notch becomes a solid bar.

A build that keeps A4 shows no tags, which is the reward for swapping the two parts.

## Implementation steps
1. Add `absent_regions` and `blocking_regions` to `ClosetState`, worked out from the build and the findings with verdict `blocks`, not from prose.
2. Pass both to `ServerView.tsx` and draw the tag there.
3. Extend the accessible region names with "not fitted" and "holds the build to A2".
4. Accept the golden digest with the reason.

## Acceptance criteria
- In the default build exactly `cpu` and `boss` carry the tag, matching `partsBlockingA3` on every step.
- `gpu`, `perc` and `riser` are drawn as not fitted in the default build.
- Choosing the A2 GPU or the riser changes the map on the next trace.
- A build whose `highestClass` is A4 has no tags.
- `scripts/smoke.sh DellPowerEdgeR360` passes.

## Risks
The fan rule also depends on the riser and boot choice; do not tag fans, since they do not block a class. Confirm with the owner that an unfitted riser should look absent when the BOSS takes its place: the README was skimmed, not checked, on that point. A backend test should tie region ids to rule ids so a new rule cannot go undrawn.
