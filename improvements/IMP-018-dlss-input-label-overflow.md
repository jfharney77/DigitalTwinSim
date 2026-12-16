# IMP-018 NvidiaDLSS: the input-sample label spills out of both ends of its box

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** `NvidiaDLSS/frontend`

## Problem
In `e2e/artifacts/NvidiaDLSS/step-6.png` the bottom strip of the pipeline map shows "Input read once · 59 times a second" running past the left and right borders of its small box, with both borders struck through the words. This is the step the twin uses to make its cost argument.

The cause is in `NvidiaDLSS/frontend/src/components/PipelineView.tsx` (around line 206). `fontSize` is computed from `r.label.length`, but when a region is shorter than 5 units the live `regionText` is joined onto the label afterwards (`${r.label} · ${extra}`), so the string actually drawn is more than twice as long as the one that was measured. The region `sample-tick` is 3 units high and one rendered frame wide (`backend/app/anatomy.py`, around line 769), so it always takes the joined branch.

## Proposed change
The box stays exactly one rendered frame wide, because its width is the point: input reaches one frame in four. The words move out of it. "Input read once" sits inside the box, and "59 times a second" is drawn immediately to the right of the box on the same baseline, in the same colour, across the three generated-frame columns where nothing else is drawn. The empty stretch to the right then reads as what it is, three frames with no input. No motion is added, and the map is dark in both themes, so nothing changes between them.

The same rule applies to any short region: if the joined string does not fit the box at the minimum size, the extra goes beside it when there is free room, and otherwise the font shrinks against the joined length.

## Implementation steps
1. In `PipelineView.tsx`, build the drawn string first and compute the fit from it.
2. Add a small helper (same folder) that returns inside, beside or shrink for a region, given the other regions' rectangles.
3. Render the beside case as a second `<text>` with `textAnchor="start"`.
4. Add a unit test for the helper over `GET /api/anatomy` geometry.

## Acceptance criteria
- At every step of every scenario, no text on the pipeline map crosses its own region's left or right edge unless it was deliberately placed beside it (helper test, using the 0.56 em per character estimate the view already uses).
- `scripts/smoke.sh NvidiaDLSS` passes and the new screenshot shows the label clear of both borders.
- The box's width is unchanged.

## Risks
The character-width estimate is approximate; check the result in the browser at the longest reading level. The scenario traces produce other numbers (for example 40 or 38 times a second in `scenarios.py`), which are the same length.
