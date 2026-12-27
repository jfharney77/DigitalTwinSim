# IMP-153 DellProRugged12Tablet: stack the four heat sources on the back shell, with the watts the limit refused

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellProRugged12Tablet/frontend`

## Problem
In the sun step four sources share one exit: 25.0 W of sun, 6.9 W of backlight, 3.0 W of platform and 8.2 W of processor make 43.1 W, all the shell can shed at 48 °C. The processor wanted 12. In `e2e/artifacts/DellProRugged12Tablet/phase-sun.png` these are small grey badges in four separate blocks, and the shell, where they meet, says only "shell 48.0 °C". Nothing shows that they add up or that 3.75 W was refused (`cpuGivenUpW`). The tilt figure lower on the page has heat arrows, but for its own angle calculation, not for this step.

## Proposed change
Make the back shell block the budget. A stack across its 88-unit width has a segment for sun, backlight, platform and processor, in that order, on one scale for the whole shift. The four segments end at the heat leaving.

When `limit` is "skin", a vertical line marks that end as "48 °C limit", and the refused watts continue past it as a hatched outline labelled with whoever gave way: "processor, 3.8 W not run" under the screen-first policy, or the dimmed backlight under clock-first. On other steps no limit line is drawn, because the trace does not say how much more the shell could take.

From the stack's lower edge, two outflow widths go to the air block: convection and radiation, 30.3 and 12.8 W.

## Implementation steps
1. Write a helper returning four segments, the refused part and the two outflows.
2. For the clock-first case, compute the refused backlight from `backlightW * nitsWanted / nitsGiven`, or add an additive backend field; check the linear relation in `engine.py` first.
3. Draw it in `PowerMapView.tsx` as an optional overlay on region `back`, keeping the temperature badge.
4. Test the sums on every step of both policies.

## Acceptance criteria
- Segments sum to `heatInW`, and the outflows to `heatOutW`, within 0.05 W.
- The limit line appears only when `limit` is "skin".
- The two policies hatch different sources in the sun step.
- Existing region ids and rectangles are unchanged; smoke passes.

## Risks
The shell block is 7 units tall, so labels may need to sit between it and the air block. Absorptance, skin limit and film coefficients are estimates and stay labelled so. Backlight watts tracked brightness linearly on the steps I compared, but I did not read the function.
