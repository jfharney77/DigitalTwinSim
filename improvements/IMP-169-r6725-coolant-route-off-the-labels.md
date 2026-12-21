# IMP-169 DellPowerEdgeR6725: take the coolant line off the part names and show two pipes, in and out

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** `DellPowerEdgeR6725/frontend/src/components/ServerView.tsx`

## Problem
On a build that needs liquid cooling the map draws a yellow coolant line, and it runs through text three times. `coolantPath()` in `ServerView.tsx` (line 240) starts at the centre of each cold plate, climbs to the centre line of the coolant tubes, follows that line the length of the block, then goes up at `tubes.x + 1.5`. In `e2e/artifacts/DellPowerEdgeR6725/step-7.png` it strikes the "Heat sink or DLC module" labels, underlines the words "Coolant tubes to the rear" along their whole length, and cuts through the "Two hot-plug power supplies" box, as if coolant flowed through a power supply.

It is also one line. A cold-plate loop has a supply and a return, and the drawing gives no way to tell that coolant comes back.

## Proposed change
Draw two thin parallel lines, supply and return. Each cold plate gets a short pair from its top edge (y 18) up to the bottom edge of the tubes block (y 16). The tubes block itself is the shared run, so nothing is drawn inside it except its name. The pair leaves from the block's top edge through the 2-unit gap between the power supplies and the risers (x 24 to 26) to the rear edge of the chassis.

Arrowheads point down on the supply and up on the return. The supply is solid and the return dashed, with a two-entry key shown only on liquid builds.

## Implementation steps
1. Rewrite `coolantPath()` to use region edges and to find the gap from the regions, not from fixed numbers.
2. Return nothing for the rear exit if no gap of at least 1.5 units exists.
3. Add the key below the map.
4. Recapture the liquid step and an air step.

## Acceptance criteria
- No part of the coolant drawing overlaps any region label or the power-supply box.
- Both cold plates show a supply and a return.
- Supply and return differ by dash and arrow direction as well as colour.
- Air-cooled orders draw none of it.
- `scripts/smoke.sh DellPowerEdgeR6725` passes; no golden changes.

## Risks
Dell's tables say whether liquid is required, not how the tubes are routed, so the key should call the route a schematic. DCI-296 plans a "needed" state for this path; build it on the new geometry. The airflow arrows also cross some labels (`airArrows`), which this item does not address.
