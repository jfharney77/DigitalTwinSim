# IMP-123 DellPowerEdgeXR5610: make each part's temperature ring say below, at or over its line as the cabinet warms

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellPowerEdgeXR5610/frontend`

## Problem
The twin compares one build in two chassis: at 45 °C the rear-accessed one has a part over its line and the front-accessed one has none. The map cannot show that. `ServerView.tsx` draws a pill on each region with its line ("≤ 50 °C"), always in the same accent colour and outline. The cabinet temperature, `ambientC`, is never passed to it. In `e2e/artifacts/DellPowerEdgeXR5610/step-7.png` the cabinet is at exactly 50 °C and the L4 slots read "≤ 50 °C" in the same style as the supplies with 5 °C to spare. From the code, pressing "Rear accessed" at that step only changes 50 to 40, leaving a part 10 °C over its line looking normal. "The same build in the rear chassis: 1" appears only in telemetry.

## Proposed change
The pill compares its line with `ambientC` and takes one of three forms.

- **Below:** outlined pill, "≤ 55 °C", region's own text colour.
- **At the line:** filled pill, dark text, "at 50 °C".
- **Over:** error-coloured pill with a cross at its left, "10 °C over", and a dashed region outline.

Before racking, `ambientC` is 0 and all pills keep the plain outlined form. "no row" stays as it is. The right-hand caption changes from "Rings: each part's line in this chassis" to "Cabinet 50 °C". The existing chassis toggle then does the teaching: same step, same cabinet, and the two L4 slots change from "at" to "over".

## Implementation steps
1. Add a pure `lineState(line, ambient)` helper returning `none`, `below`, `at` or `over` and the difference.
2. Pass `ambientC` to `ServerView` and draw the three forms.
3. Put the state in each region's accessible name.
4. Extend the Blocks legend with the three forms.

## Acceptance criteria
- Front accessed, step 7: both GPU pills read `at`, none read `over`, matching `partsAtTheirLine` and `partsRunningAboveTheirLine` of 0.
- Rear accessed, step 6 (45 °C): the GPU pills read `over` by 5 and no other pill does, matching `otherChassisPartsAboveTheirLine` of 1.
- Rear accessed at 40 °C: the GPU pills read `at`.
- The `psu-fail` scenario's pills still use `ceilingNowC`; `scripts/smoke.sh DellPowerEdgeXR5610` passes.

## Risks
The counter counts parts (one L4 model) while the map has two slots, so one line of caption should say so. Do not add airflow arrows: the README states that no page read gives either chassis's airflow direction.
