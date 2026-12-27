# IMP-157 NvidiaGeForceRTX5090: draw one current meter on the 12 V plane and six pins with none

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `NvidiaGeForceRTX5090/frontend`

## Problem
The second half of the twin's idea is that the card checks the total and cannot see how the six pins share it. In `e2e/artifacts/NvidiaGeForceRTX5090/step-7.png`, at full power, the six pins are identical lit squares saying "12 V", as they are at idle. The plane above them says "total current only" and shows no current. The one number drawn on the map is the bar in the cable, from `budgetBar()` in `CardView.tsx`. The even and uneven cases are a table in the sidebar (`sharing`, with `pinAmps`), far from the pins they describe.

## Proposed change
Put a meter on the plane: a solid dial mark and the reading "46.9 A measured" from `connectorAmps`. Inside each pin draw a column of current against the 9.2 A rating, with a dashed outline, the sign for "worked out, not measured". At full power each stands at 7.82 A.

Above the map add a two-way choice, "shared evenly" and "two good contacts, four poor", active on the two full-load steps. The second redraws the pins from the matching `sharing` row: two columns run past the rating line to 19.85 A and get a spill mark, and four drop to 1.8. The meter on the plane does not move. That contrast is the point, and a caption states it: "the card sees the same 46.9 A".

## Implementation steps
1. Add a helper choosing pin amps from `evenSharePinAmps`, or from a `sharing` row on steps where `connectorAmps` equals the row's.
2. Draw the columns in regions `pin-1` to `pin-6` and the meter in `input-plane`, behind optional props.
3. Clip over-rating columns at the pin's top edge and add the spill mark there.
4. Add solid for measured and dashed for worked out to the key.

## Acceptance criteria
- The six pin values sum to `connectorAmps` within 0.1 A in both cases.
- The plane's reading is identical in both cases.
- Pins past the rating are marked by shape as well as colour, and their count equals `pinsOverRating`.
- Every other step ignores the choice; smoke passes in both scenarios.

## Risks
The uneven resistances are illustrative, chosen to give a pattern like a published measurement, and that sentence must sit beside the choice. Some partner cards do measure each pin; the twin handles this with `visibleToTheCard`, so the drawing must read it. At the half-seated scenario, whose trace has another shape, the columns should be hidden.
