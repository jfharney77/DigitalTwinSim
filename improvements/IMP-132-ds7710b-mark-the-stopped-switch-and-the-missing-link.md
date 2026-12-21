# IMP-132 DellConnectrixDS7710B: draw the failed unit as failed, and label the link that is deliberately not there

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellConnectrixDS7710B/frontend`

## Problem
Two parts of the map say the wrong thing or nothing.

In `e2e/artifacts/DellConnectrixDS7710B/step-8.png` switch A's power-and-fan unit has just failed and it is outlined in bright yellow, exactly like switch B, the hosts and the arrays, which are the things still working. `active_regions` includes `unit-a` and `FabricView.tsx` has no failed style. Switch A itself is only unlit, the look it has on any quiet step. The page's own legend promises "Failed: dashed outline".

Between the switches is a small dotted rectangle with nothing in it. It is the region `no-isl`, labelled "no ISL", and it is the reason a fault on one fabric cannot reach the other. The box is 4 units wide, so the computed label size falls under the 0.95 cutoff and the text is dropped.

## Proposed change
At `unitfail` and `failover`, when `switch-a` is missing from `switchesUp` after having been in it, draw `switch-a` with the dashed failed outline and the word "stopped". At `unitfail`, draw `unit-a` the same way with "failed" in place of the accent outline.

Give the dotted box real words: the label turned on its side, "not linked", with a short broken line from each switch toward it that stops before it. A cross-out would read as a fault, and this gap is by design.

The half-zoned scenario uses the same marks, so when host 7 goes dark the reader can see which switch went first.

## Implementation steps
1. Add a pure `stoppedSwitches(trace, i)` helper: up on an earlier step, not up now.
2. Add a `failed` prop to `FabricView`, with the tag text, following the style in `DellIDRAC/frontend/src/components/BlockView.tsx`.
3. Allow a vertical label for the `ghost` kind and shorten its text in the view.
4. Put "stopped" and "failed" in the accessible names.

## Acceptance criteria
- At step 8 `unit-a` and `switch-a` are dashed and carry a word; at step 10 both are normal again.
- At step 0, with both switches dark, neither is marked stopped.
- The label in the gap is readable at 1440 px and stays inside its box.
- `scripts/smoke.sh DellConnectrixDS7710B` passes in both scenarios.

## Risks
The region's own label, "no ISL", is also its accessible name; keep that or explain the term. The single-unit reading is the twin's interpretation of Dell's page, as the step text already states, so the mark should not add to it.
