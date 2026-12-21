# IMP-114 DellPowerEdgeR7625: give the second processor its missing name, and draw which slots each socket owns

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPowerEdgeR7625/frontend`, `DellPowerEdgeR7625/backend/app/anatomy.py`

## Problem
The block this twin is about has no name on the map. In `e2e/artifacts/DellPowerEdgeR7625/phase-second-socket.png` "Processor 1" is labelled and the matching block on the right is blank. Its label is "Processor 2 (empty in the default)". `ServerView.tsx` hides a label whose type would fall below 1.05 units, and 34 characters in a 22-unit block come to just under that. So the second socket is nameless on every step, and once it is filled the label would be wrong as well.

The slogan, "the socket owns the slots", has no drawing either. The trace gives `slotsCpu1` and `slotsCpu2` (3 and 0, then 3 and 5), and no line joins a riser to a processor. The verdict card adds to the confusion: it reads "3 slots wired, 12 DIMM slots usable" for the starting build, directly above "DIMM slots usable 24 of 24" for the step.

## Proposed change
Shorten the label to "Processor 2". When the socket is in `absentRegions`, the block says "empty socket" under the name.

Draw one line from each processor to each riser it serves: riser 1 to processor 1, risers 3 and 4 to processor 2, and riser 2 to both, as manual Table 1 (quoted in `rules.py`) gives it. Each processor carries a row of ticks, one for each slot wired to it, from `slotsCpu1` and `slotsCpu2`. With the socket empty its lines are dotted and it has no ticks. Filling it turns the lines solid and adds five ticks in one step.

Head the verdict card "The starting build" so it is not read as the step's answer.

## Implementation steps
1. Change the label in `anatomy.py` and accept the golden digest.
2. Serve the riser-to-processor owners once, in the anatomy response, so the frontend does not copy the table.
3. Draw the lines in the gap between the rear row and the processors, behind the rear drive module block.
4. Add a small test that every region label on this map is drawable at the component's minimum size.

## Acceptance criteria
- "Processor 2" is readable on all eight steps and on the tour.
- Solid ticks equal `slotsCpu1 + slotsCpu2`.
- At step 0 no solid line reaches processor 2.
- Changing to Riser Config 4 changes the ticks from 3 and 5 to 2 and 4.

## Risks
Tours and the glossary may quote the old label; search before renaming. `rules.py` records slot totals for each processor, not for each riser, so ticks belong on the processor. Some of the 16 configurations use paddle risers or leave a riser out; a line to an unfitted riser must not be drawn, and this spec has not worked out that list.
