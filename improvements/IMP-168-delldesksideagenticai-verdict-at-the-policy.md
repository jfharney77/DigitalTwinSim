# IMP-168 DellDesksideAgenticAI: move the refusal off the block borders and show the policy layer making it

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** `DellDesksideAgenticAI/frontend/src/components/StackView.tsx`

## Problem
The refused tool call is the twin's central moment, and its label cannot be read. In `e2e/artifacts/DellDesksideAgenticAI/phase-refused.png` "outbound request refused, nothing sent" sits on the bottom borders of the Tools and Local data blocks. `StackView.tsx` (around line 263) puts the line 1.5 units below the Tools block and the text baseline 0.7 above the line, at font size 1.3. The gap between Tools, which ends at y 14, and the inference route, which starts at y 17, is only 3 units, so the letters overlap the borders.

The line also starts at the agent, passes straight through the Policy layer, and stops with a cross at the edge of the desk. The step's prose says the policy layer refused it. The drawing says the edge did.

## Proposed change
Put the decision where it is made. The line leaves the agent and stops inside the gap just before the policy band with the cross drawn on the band's left edge. From the band to the desk boundary the route it would have taken is drawn as a thin ghost, plainly different from a live line, with no arrowhead.

The label moves to the free strip above the top row (y 0 to 4 in map units), right of the policy band, with a short leader down to the cross. It is set at the size of the other region labels.

## Implementation steps
1. In the refused branch, end the solid line at `policy.x` and draw the cross there.
2. Add the ghost segment from the band to `boundary.x`.
3. Move the label and leader; leave allowed calls as they are.
4. Capture the refused step again and compare.

## Acceptance criteria
- At the refused step the label overlaps no block border and no other text at the default map size.
- The cross touches the policy band, not the desk boundary.
- The ghost and a live path differ in dash and in arrowhead as well as colour.
- The two allowed calls are drawn as before.
- `scripts/smoke.sh DellDesksideAgenticAI` passes; no golden changes.

## Risks
DCI-301 plans to keep every call as a dart through the policy band, with the stopped one "at the edge". The two must agree on where a refusal stops; I suggest the policy band, and DCI-301 should be amended if this is accepted. The region list has no separate record of which rule fired, so do not name one on the map.
