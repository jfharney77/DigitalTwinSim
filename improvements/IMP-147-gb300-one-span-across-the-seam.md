# IMP-147 DellProMaxGB300: lay the 480 GB model across one 748 GB bar, over the seam between the two memories

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellProMaxGB300/frontend`

## Problem
The twin's claim is one address space: a model larger than the GPU's memory sits in it without being copied. The map has a bar for that space, and in `e2e/artifacts/DellProMaxGB300/step-6.png` it is a purple rectangle containing a label. The weights have been mapped by then, 220 GB in HBM and 260 GB in LPDDR5X (`weightsHbmGb`, `weightsLpddrGb`), but `DeskView.tsx` takes only a `loads` boolean. The two memory blocks are empty too. The link that makes the space coherent has no name on screen: "NVLink-C2C · 900 GB/s" does not fit its 10-unit block at the minimum font size, so the code drops the label.

## Proposed change
Draw the address-space bar to scale: 748 GB wide, with a thin seam at 496 GB where LPDDR5X ends and HBM begins. When the model is mapped, one continuous outlined span of 480 GB is laid over the bar, crossing the seam, with 260 GB on the left and 220 on the right. Under it, a light drop line joins each part to the memory block that holds it, and the two blocks show the same amounts as a fill level.

Before "post" the bar is dashed, because `coherentMemoryGb` is 0. The caption on the span reads "one model, 0 GB copied", from `explicitCopiesGb`.

Label the link block "NVLink-C2C" in two lines so it is always named.

## Implementation steps
1. Add a pure helper from the step and the two capacities to span edges; take the capacities from anatomy data, not typed into the component.
2. Draw the seam, span and fills in `DeskView.tsx` behind optional props.
3. Allow a two-line label for the `c2c` region.
4. Shorten the load path so it starts at the span's LPDDR5X part and does not cross a label.

## Acceptance criteria
- The span's two parts have the ratio 260 to 220 and join at the seam with no gap.
- No span is drawn before the "map" step.
- The link's name is visible at the default zoom.
- Region rectangles and tour cameras are unchanged; smoke and keyboard runs pass.

## Risks
Real physical addresses are interleaved and fragmented; the span shows amounts, not address order, and the caption must say so. 496 plus 252 equals 748, but the twin notes an earlier announced figure of 784, so keep one source for the numbers. DCI-154's placement panel answers a different question, what to put where.
