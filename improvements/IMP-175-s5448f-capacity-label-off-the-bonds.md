# IMP-175 DellPowerSwitchS5448F: move the capacity reading to where it covers nothing, and keep the cables off the switch name

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellPowerSwitchS5448F/frontend/src/components/FabricGlyphs.tsx`, `FabricView.tsx`

## Problem
DCI-161 put a capacity bar under the logical switch. The bar fits; its label does not. In `FabricGlyphs.tsx` (line 247) the label's dark plate is 30 units wide and 2 tall and starts 1.3 units below the logical switch, so it spans y 43.3 to 45.3. The bonds start at y 45. `e2e/artifacts/DellPowerSwitchS5448F/step-7.png` shows the plate, "4,800 of 9,600 Gb/s to servers", cutting the top edges off Bond 2 and Bond 3 at the step where the reader is asked to look at exactly those bonds. It also hides the ends of the cables that arrive there.

The leaf-to-bond cables also show through the translucent logical-switch band and cross its name, "One logical switch, the LACP partner every server sees". A comment in `FabricView.tsx` (line 130) says this is deliberate, so the second half of this item is a design choice to confirm.

## Proposed change
Place the reading in the empty column at the right of the logical switch (x 94 to 100 plus the map margin), in two short lines: "4,800" and "of 9,600 Gb/s". The bar keeps its place and its full width. The plate is removed.

Cables stop at the top edge of the logical switch and start again at its bottom edge, as short ticks at the same x. That is also what the block means: the server sees one partner, not the two cables behind it. The gap between the band and the bonds then shows only the bar and the cable ends.

## Implementation steps
1. Move the label and drop the plate rectangle in `FabricGlyphs.tsx`.
2. Split each leaf-to-bond cable into two segments around the band in `FabricView.tsx`.
3. Check that the "× 12 each" note beside Bond 4 stays clear of the new text.
4. Add a test on the label box against the bond rectangles.

## Acceptance criteria
- The capacity text overlaps no region at any step, in either leaf-reload phase.
- No cable is drawn inside the logical-switch band.
- Each cable's two segments share one line, so it can still be followed to its leaf.
- The bar's fill fraction is unchanged.
- `scripts/test_frontends.sh` and `scripts/smoke.sh DellPowerSwitchS5448F` pass; no golden changes.

## Risks
The right column is narrow, about 8 units with the margin, so the text needs a size near 1.5 and may fail on a phone; there it can repeat in the caption. The tour's look function dims cables by region, and both segments must follow it. DCI-161 tests may pin the label position.
