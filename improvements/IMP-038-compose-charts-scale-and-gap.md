# IMP-038 compose: give seam charts a scale and a shaded gap, and drop the empty loop boxes

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** compose/frontend

## Problem
`SeamCharts.tsx` draws each chart as lines on a dark rectangle with a cursor, with no value ticks and no time labels; the only numbers are those at the cursor. In `chain-factory-fed.png` a reader cannot tell how tall the tokens plateau or the facility power step is, and the two PUE lines are a flat stripe pinned to the top because the y range is forced to start at 0. Beside them, "The loop settling" shows three empty boxes titled `liquid_kw`, `cap_pct` and `carried_cap_pct` when the loop converged in one iteration (`IterationPanel.tsx`).

## Proposed change
- Each chart gets two faint value labels (top and bottom of range) inside the left edge and start, middle and end times under the last chart.
- On charts marked as the seam, the area between the two solid series is filled with a translucent amber hatch, so the gap is visible as area and vanishes where they agree. A small "largest gap" marker sits at `seam.worstTick`.
- When every series sits far above zero relative to its spread (PUE), the axis starts near the minimum and says so with a broken-axis mark at the bottom.
- Loop panel with one iteration: a single sentence, "Settled on the first pass", and no boxes. With more, each series is titled in words with its unit and shows first and last value.

## Implementation steps
1. In `SeamCharts.tsx`, extract the range calculation into a pure function; add ticks, the area path and the worst-tick marker.
2. Pass the matching seam's `worstTick` from the trace into the chart.
3. In `IterationPanel.tsx`, add the one-iteration branch and a key-to-label map.
4. Unit-test the range function and the area path.

## Acceptance criteria
- Every seam chart shows two value labels with the unit.
- The facility power chart shows a hatched band; the tokens chart shows none where the lines coincide.
- A one-iteration chain renders no empty chart box.

## Risks
The SVG uses `preserveAspectRatio="none"`, which stretches text; labels must be HTML overlays or the SVG must be sized to its container.
