# IMP-106 DellPowerEdgeR670: draw the bytes from each half of the drives to the card, with the share that crosses UPI

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR670/frontend`

## Problem
Whose lanes a drive rides is the subject, and the map shows neither ownership nor a path. `ServerView.tsx` draws 22 identical bays and two processors with nothing joining them. At the main step, "Half the bytes cross between the processors", all the bays, both processors and the card light in one colour, and `crossSocketGbps` = 25 of `servedGbps` = 50 is a telemetry line. Step 7, where half still crosses with two cards, differs from step 6 only in whether the UPI block is lit. I looked at `step-5.png` and `step-7-striped.png` in `e2e/artifacts/DellPowerEdgeR670/`; the first was captured with the "Local" switch on, which dims bays 12 to 20 and the two rear bays.

The trace knows which processor each device rides: every entry in `devices` has `socket` and `assumedSocket`.

## Proposed change
Bays carry an ownership mark along their top edge: one notch for processor 0, two for processor 1. Where `socketBasis` is `unpublished` the mark is dashed, because the drive split is the twin's assumption.

From the run step on, one band leaves each half of the bays for its processor, and one leaves each processor for its card. Width follows GB/s on one scale. When bytes cross, a band passes through the UPI block carrying `crossSocketGbps`, with the figure beside it. Aligned data leaves UPI empty and the block reads "0 crosses". Reading steps 5, 6 and 7 in turn then gives: half crosses, none crosses, half crosses again with twice the traffic.

The placement switch under the map already produces another reading of the step (`shown`); the bands follow that reading.

## Implementation steps
1. Write a pure helper from `devices`, `servedGbps`, `crossSocketGbps`, `nics` and `idleDrives` to a list of bands that conserve bytes at each processor.
2. Route the bands through the gaps between blocks, behind labels.
3. Draw ownership marks from the map-lanes step onward.
4. Test the helper on every step and on all three placements.

## Acceptance criteria
- Bands into the cards sum to `servedGbps`, and the UPI band equals `crossSocketGbps`.
- No band is drawn before the run-read step.
- With "Local", idle bays have no band.
- Assumed ownership is distinguishable from third-party wiring without colour.

## Risks
The front bays sit below the fan block, so the bands must cross it; draw them thin and low-contrast there. Splitting traffic evenly inside each half is implied by the striping, not stated per drive, so draw one band per half and not 22. The step text still describes the trace's own placement when the switch is used, as the page already says.
