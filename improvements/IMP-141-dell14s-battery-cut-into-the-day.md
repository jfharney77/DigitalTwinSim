# IMP-141 Dell14S: cut the battery block into the day's activities, so 70 Wh is seen being spent

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `Dell14S/frontend`

## Problem
The twin says a battery-life claim is a wattage taken from one 70 Wh pack. In `e2e/artifacts/Dell14S/phase-streaming.png` the battery is the largest block on the map, 68 by 21 units, and it is an empty red rectangle on every step. `BoardView.tsx` receives only `active`, so no trace value reaches it. The spending appears as two thin line charts under the fold. The trace also says whether each step's draw comes from Dell's claim, is borrowed or is an estimate (`basis`), and that is only a sentence in the telemetry panel.

## Proposed change
Fill the battery block with a horizontal strip 70 Wh wide. Each step played so far takes a slice as wide as the Wh it used, starting from the right, and the rest stays solid as charge remaining. On the default day the slices are 0.32, 8.75, 6.00, 7.78, 3.59 and 0.80 Wh, leaving 42.77.

The slice pattern carries `basis`: solid for `dell-claim`, diagonal hatch for `borrowed`, dotted outline for `estimate`. A reader then sees how little of the day rests on a Dell test of this machine. Slices at least 5 Wh wide carry a short activity name; narrower ones have only a title. The remaining part reads "47.2 of 70 Wh". The pack label stays at the top of the block.

## Implementation steps
1. Add a pure helper that turns the trace and cursor into slices from successive `drawnWh` differences, with `phase` and `basis`.
2. Pass the slices to `BoardView.tsx` as an optional prop and draw them inside the region with id `battery`, below its label.
3. Add a three-pattern key under the map; leave the anatomy page and tour drawing unchanged when the prop is absent.
4. Unit-test the helper on the default day and one 16S configuration.

## Acceptance criteria
- Slice widths plus the remaining part equal `batteryWh` to within 0.01 Wh on every step.
- The three `basis` values are distinguishable in a greyscale screenshot.
- No region id or rectangle changes; `scripts/smoke.sh Dell14S` and `--keyboard` pass.

## Risks
The boot slice is about 0.3 units wide and will be a hairline; do not widen it, because the strip is to scale. The slice colours should not reuse the accent yellow, which means "lit". I read only the default configuration's trace, so check a high-draw one for a pack that empties before the day ends.
