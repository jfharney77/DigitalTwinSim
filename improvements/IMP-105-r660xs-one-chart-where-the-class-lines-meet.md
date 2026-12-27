# IMP-105 DellPowerEdgeR660xs: draw the three class ceilings on one altitude chart, so the reader sees them meet near 3,000 m

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPowerEdgeR660xs/frontend`

## Problem
The twin's idea is that three lines converge, and no drawing shows it. In `e2e/artifacts/DellPowerEdgeR660xs/phase-crossing.png` the A2, A3 and A4 ceilings are separate strips. `TraceCharts.tsx` scales each strip to its own minimum and maximum, so a fall from 35 to 27.8 °C looks the same as one from 45 to 27.8 °C. The horizontal axis is the step number, so the last 648 m take three of the chart's seven intervals. The docstring in `viz.py` says the lines are drawn "against altitude ... so the reader sees the lines close", which is not what renders.

Two smaller errors share the page. `twin.ts` labels the processor "EPYC socket" in the legend, though this is a Xeon server. The verdict card also keeps the headline for the altitude picked in the form, "Rated to A3; 40.00 °C at 0 m", while the step is at 3,042.9 m.

## Proposed change
One chart under the map. Altitude runs along the bottom from 0 to 3,048 m and temperature up the side from 25 to 45 °C. A2 is solid, A3 dashed and A4 dotted, each named at its left end. The gap between A2 and the build's own ceiling is shaded and labelled with `extendedRatingWorthC`, so the reader watches 5.00 °C shrink to nothing. A vertical line marks the current step, and the two crossings have small rings.

The map stays as it is. Correct the legend to "Xeon socket", and say in the card that the headline is for the altitude picked in the form.

## Implementation steps
1. Build the chart as a pure SVG component from `altitudeM` and the three ceiling fields of the trace steps.
2. Connect the step points with straight segments: the derating is linear above 900 m, and a step sits at 900 m.
3. Remove the first `ChartSpec` from `viz.py` so the numbers are not drawn twice, and correct its docstring.
4. Fix `KIND_LABEL.cpu` and the comment in `models.py`.

## Acceptance criteria
- All three lines share one scale, and at sea level are 5 °C apart on it.
- The marker's x position is proportional to `altitudeM`.
- At 3,000 m the A2 and A3 lines touch.
- "EPYC" appears nowhere in this twin's UI.
- The golden digest is accepted with the reason, and the smoke run passes.

## Risks
The trace climbs from 0 m whatever altitude the form holds (checked at 1,600 m), so a second, fainter marker for the picked site may be wanted. Beyond 3,000 m the lines are about 0.1 °C apart and will look merged, so the printed spread (`classSpreadC`) has to carry that part. A refused build has one step and no lines.
