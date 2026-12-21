# IMP-111 DellPowerEdgeR760xd2: show every part's distance to its limit, so the reader sees a rear disk, not a processor, set the fans

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR760xd2/frontend`, `DellPowerEdgeR760xd2/backend/app`

## Problem
The surprise is at step 6: "A disk sets the fans: a rear disk holds them at 87 %". The map marks it only by lighting the rear drives and the fans. In `e2e/artifacts/DellPowerEdgeR760xd2/phase-fans-settle.png` the strip under the map gives the air temperature at six places, which rises evenly to the back and says nothing about who is closest to trouble. The figures that answer it, a rear disk at 60.0 °C on a 60 °C limit while the processor case is at 81.5 °C on an 86 °C target, are in the side column without their limits. A reader sees 81.5 beside 60 and picks the wrong part.

`ServerView.tsx` can hatch parts over their limit, but only in the failed-fan view.

## Proposed change
Each of the four protected parts (front row, middle row, processors, rear drives) gets a short vertical gauge inside its block. The top of the gauge is that part's own limit. The fill rises to its temperature, and the gap above it is the margin, printed as "15.5 K left" or "0 K left".

All gauges share one scale in kelvin of margin, so their tops line up and the smallest gap stands out even though the limits differ. The part named by `setsFans` gets a solid cap on its gauge, and a thin line runs from that cap to the fan block, ending at the duty figure.

A gauge appears when the air reaches that part, in the order the trace tells it. Swapping out the rear module moves the cap to another part.

## Implementation steps
1. Add a `margins` list to each step, reusing the existing `PartMargin` model (`tempC`, `limitC`, `marginK`), holding only the parts reached so far.
2. Draw the gauges in `ServerView.tsx` from that list, beneath the part names.
3. In the failed-fan view let the hatch replace the gauge, not sit on it.
4. Accept the golden digest with the reason.

## Acceptance criteria
- On the default build the smallest margin belongs to the part in `setsFans`, checked by a backend test.
- The smallest disk margin equals `diskMarginK`, and the processor margin equals `cpuMarginK`, on every step.
- No gauge is drawn for a part this build does not fit.
- A rear SSD module uses its own limit, not the hard drive's.

## Risks
The processor target is the twin's calibration and not a Dell limit, so its gauge needs "estimate" in its text. A build held at the fan floor has `setsFans` naming no hot part, and then no cap should be drawn. Two processors share one value, so one gauge in the first of them is enough.
