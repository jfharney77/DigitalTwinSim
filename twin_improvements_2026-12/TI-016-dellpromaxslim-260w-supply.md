# TI-016 DellProMaxSlim: on the 260 W supply the label does bind, holding every processor to 100 W beside a 70 W card

- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin's lesson is three ceilings that bind before the supply's total. That is true of the 360 W unit. Dell's manual also lists a 260 W Bronze unit, and there the total is the first ceiling: 260 minus 70 for the card and 90 for everything else leaves 100 W.

## Current state
- `DellProMaxSlim/backend/app/engine.py` defines `psu-260` (18 A and 16 A rails) and the catalog lists it.
- `RATING_W` is fixed to the 360 W unit: `ledger`, `total_cap_w`, `build_row` and `GET /api/budget` use nothing else.
- DCI-172 records the 260 W unit as manual-only and asks for no computation on it.

## Proposed design
- `supply=360|260` on `GET /api/budget`, default 360; `total_cap_w` and `ledger` take the rating and the unit's rails.
- On 260 W with the fitted card: burst 100 W (binding `total`, against the rail's 194.4), sustained 100 W on the 125 W cooler instead of 125. With a 50 W card, 120 W.
- A 65 W processor's burst of 121 W or more is also held at 100, so turbo is what the smaller unit removes; base power survives.
- `all_builds` gains the supply axis, with an open reason "the peak sum passes 260 W unless the processor is capped".
- The turbo chart takes the 100 W ceiling.
- Efficiency: Bronze curve with its certified points, not the Platinum one.
- UI: a supply picker; the headline sentence changes with it.

## Implementation steps
1. Re-read the manual's power ratings and which builds Dell ships with 260 W, if it says.
2. Parameterise rating, rails and efficiency curve.
3. Extend the matrix, turbo and tests.
4. Picker and copy.

## Acceptance criteria
- `supply=360` responses are byte-identical.
- On 260 W no step's `dcWatts` exceeds 260 for any offered processor and card.
- With the 285K, 125 W cooler and 70 W card, burst and sustained are 100 W and `cpuBinding` is `total`.
- Rail current never exceeds 18 A.
- The 260 W results carry "not on the US configurator".

## Sources to confirm
- Dell owner's manual FCS1250 (260 W rails and Bronze rating). 80 PLUS Bronze 115 V points.
- The 90 W allowance is an estimate and sets the 100 W figure directly; show the result at 70 and 110 W as well.

## Risks
- Dell may not sell the 260 W unit with a 70 W card. If so, say the combination is hypothetical and default the card to 50 W on that supply.
- The firmware's actual cap is unpublished.
