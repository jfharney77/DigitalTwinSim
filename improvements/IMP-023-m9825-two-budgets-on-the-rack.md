# IMP-023 DellPowerEdgeM9825: draw the two budgets that pay for the cores, and the 32 enclosures off screen

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeM9825/frontend`

## Problem
The twin's idea is that 36,864 cores are online only because the power shelves and the coolant can both pay for them. In `e2e/artifacts/DellPowerEdgeM9825/step-7.png` the map shows four of the 36 enclosures with every block lit gold, the same lighting from the operating-system boot onward, and no sign of either budget. The trace has both on every step (`itWatts`, `shelfCapacityWatts`, `liquidWatts`, `airWatts`, `flowLpm`, `coolantRiseC`, `coresOnline`, `coresSupported`): load goes from 0 to 108,000 W against 132,000 W of shelf capacity, and these appear only as text in the telemetry panel.

## Proposed change
Two horizontal bars on the map and one strip. Under "Power shelves + busbar", a bar spanning its width: the full length is `shelfCapacityWatts`, the filled part is `itWatts`, and the unfilled remainder is labelled with the headroom in kW. Above "Facility water", a bar of the same total scale split into two segments, `liquidWatts` in the coolant blue already used by the flow dots and `airWatts` in grey pointing toward the rear-door heat exchanger, so the two bars are visibly the same watts going in and coming out.

Down the outer right edge, a strip of 36 small ticks, one per enclosure, four of them bracketed and labelled "drawn here". Ticks are hollow while `coresOnline` is 0 and fill once the operating systems boot, with the count "36,864 of 36,864 supported" beneath. Fill lengths ease over 300 ms; under reduced motion they change at once. The map is dark in both themes.

## Implementation steps
1. In `RackView.tsx`, accept a `budgets` prop built in `App.tsx` from the current step.
2. Draw the two bars in the margin space, deriving positions from the shelf and facility-water regions.
3. Draw the tick strip; widen the view box rather than moving any region.
4. Add a unit test for the bar lengths.

## Acceptance criteria
- At each step, filled power length over total equals `itWatts / shelfCapacityWatts`.
- The two heat segments sum to the power fill (the engine already asserts the heat split).
- At step 0 both bars are empty and all 36 ticks hollow.
- Region geometry and tour tests are unchanged; `scripts/smoke.sh DellPowerEdgeM9825` passes.

## Risks
The 72-node rack figure is carried over from a previous model, as the twin's own telemetry note says; the strip must not present it with more confidence than that note.
