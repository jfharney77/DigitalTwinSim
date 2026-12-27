# IMP-119 DellPowerEdgeT360: outline only the parts that changed since the last build, so one card and its fan stand out

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellPowerEdgeT360/frontend`

## Problem
The twin's point is that one 60 W card takes a quiet office tower to a data-centre noise category. Between "Full memory, eight drives" and "One 60 W card" exactly two regions are added, `slot-2` and `fan-card`. The map hides it, because every powered part is outlined: 18 of the 19 blocks in `e2e/artifacts/DellPowerEdgeT360/phase-card.png`, which was captured one step later, at the cap. The two new ones look like the other sixteen. Then the cap step lights the same set again, so the map does not change at all while the machine drops from 7.5 to 5.9 bels.

`TowerView.tsx` has a single `active` style. The trace offers more: `cardWatts`, `cardFanFitted`, `powerCapped`, `buildId` and `refused`.

## Proposed change
Separate "powered" from "changed". Powered parts keep the brighter fill and lose the heavy outline. A part that joined since the previous build gets the accent outline and a small plus mark in its corner. A part that left gets a dotted outline and a minus, which happens at the last step, when the card goes to another room.

Slot 2 draws the card itself with its watts, "60 W". At the cap step it adds a short bar across the card's end and the word "capped". Where `refused` is set, both supplies carry a cross and the socket stays connected to nothing.

The reader then sees, in order: two supplies added, storage added, one card and one fan added, a cap on that card, a refusal, the card removed.

## Implementation steps
1. Write a pure function that compares a step's `activeRegions` with those of the last step whose `buildId` differs, giving added and removed sets.
2. Compare the fullest step of each `buildId`: the first `quietest` step is unplugged and the supply step lights only three parts.
3. Pass both sets and the card fields to `TowerView.tsx`.
4. Update the legend and hint text for the two marks.
5. Unit-test the sets for all eight steps.

## Acceptance criteria
- At step 4 the added set is exactly `slot-2` and `fan-card`.
- At step 5 no part is marked added, and the card reads "capped".
- At step 7 those two parts are marked removed.
- Added and removed can be told apart without colour.
- `scripts/smoke.sh DellPowerEdgeT360` passes, including the tour.

## Risks
The shared lit-region pulse and the tour depend on the class `region-active`, so keep that class on powered parts and change only how this twin styles it, or the tour will dim. Step 1 follows an unplugged machine, where everything would count as added; show it plain. This does not draw sound itself; the Rooms panel already covers that.
