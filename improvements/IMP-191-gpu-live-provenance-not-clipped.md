# IMP-191 GPU Live page: stop cutting "not captured on hardware" off the die heading

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** GPU/frontend/src/components/LiveViz.tsx

## Problem
The heading drawn inside the live die says where the block placement came from. For an authored recording it is meant to read "... REPRESENTATIVE BLOCK PLACEMENT (%smid) — NOT CAPTURED ON HARDWARE". In `e2e/artifacts/GPU/live.png` it stops at "(%smid) —" at the edge of the die. The part that is lost is the disclaimer.

The cause is in `LiveDieView` (`LiveViz.tsx`, around lines 131 to 151): one SVG text line, 11 units tall with `letterSpacing="4"`, starting at the left margin, with no wrap and no width limit, on a viewBox 778 units wide for a six-column die. The prefix is the device name in capitals, so a longer name clips sooner. The "MODELED PLACEMENT (RECORDED ON ...)" variant includes two device names and has the same construction. A caption above the die does say the recording is representative, so the fact is still on the page, but the label written to travel with the picture does not.

## Proposed change
Two lines in the die's header band:

- First line: the device name, normal case, no letter spacing.
- Second line: the provenance as a sentence. "Representative placement, not captured on hardware", "Placement captured on this device", "Modelled placement, recorded on <device>", or "Timing only: no placement data".

The second line carries a small shape before it, so provenance is visible at a glance and without colour: a filled square for captured, a half-filled one for modelled, a hollow one for representative or timing only. If a device name is still too long it wraps to another line in the band; the provenance never truncates. The header band grows by about 14 units and the tiles keep their size.

The compact die used beside lessons gets the same two lines.

## Implementation steps
1. Write a pure `provenance(state, representative)` returning `{kind, text}` and unit-test every branch.
2. Replace the single `<text>` with two and raise `TOP`.
3. Wrap long names by measured or estimated width.
4. Add a smoke assertion on `#live` that each die heading's bounding box lies inside its SVG.

## Acceptance criteria
- On the Live page the words "not captured on hardware" are fully visible at 1440 and 390 px.
- All five states of the heading fit inside the die for the longest name in `profiles.py`.
- The wording of the captured case still makes no stronger claim than today.

## Risks
Tests or the recordings' fixtures may match the old capitals. The screenshot shows the representative case; I inferred the clipping of the modelled case from the code and did not render it.
