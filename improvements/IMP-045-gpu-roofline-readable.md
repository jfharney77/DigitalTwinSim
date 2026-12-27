# IMP-045 GPU: move the roofline under the die at a size where its labels can be read

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** GPU/frontend (App.tsx, RooflineChart.tsx, Counters.tsx, styles.css)

## Problem
The roofline drawn inside the Counters card (built as DCI-016) is squeezed into the narrow side column. In `e2e/artifacts/GPU/sim.png` it is a thumbnail roughly 150 px wide whose axis titles, tick values, "ridge" label and tile-size point labels are unreadable specks, while the area below the die, about 700 px wide and 3,000 px tall, is mostly empty. The roofline is the subject of the first course module (`Learn/modules/m1.html`), which sends the reader to read intensity and ridge point here.

## Proposed change
- The chart moves to the main column under the bank strip and matrices, full column width and about 300 px tall, with 12 px minimum text.
- The current tile size is a large filled point with a dropped guide line to the x axis reading "0.25 MAC/byte"; the other tile sizes are hollow points that can be clicked to set the tile size.
- The ridge is a labelled vertical line; the two sides are named "memory sets the pace" and "compute sets the pace".
- The regime, intensity and ridge rows stay in Counters, and the card keeps a one-line link "see the roofline" that scrolls to the chart.
- When precision or die changes, the point moves along; no transition under reduced motion.

## Implementation steps
1. Render `RooflineChart` from `App.tsx` in the main column; pass an `onPickTile` callback.
2. Make its view box and font sizes follow the measured container width.
3. Make points focusable with a label stating tile size, intensity and whether it is memory or compute bound.
4. Update the GPU smoke manifest selectors and check the m1 module's wording ("In the Roofline box") against the new place.

## Acceptance criteria
- No text in the chart renders below 11 px at 1440 px or at 390 px.
- Clicking a point changes the tile slider and the trace.
- `pytest Learn` passes.

## Risks
The sizes quoted above are read off a screenshot, not measured in the DOM. `Learn/course.js` text naming the box may need the same edit.
