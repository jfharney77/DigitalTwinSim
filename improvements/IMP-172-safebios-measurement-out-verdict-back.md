# IMP-172 DellSafeBIOS: draw the measurement leaving the PC and the verdict coming back from outside

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellSafeBIOS/frontend/src/components/TrustView.tsx`

## Problem
The twin's one idea is that the verdict comes from outside the machine. `TrustView.tsx` draws no path at all between the PC and Dell's cloud. A step lights some boxes and leaves the rest to the caption. In `e2e/artifacts/DellSafeBIOS/step-10.png` and `verify.png` the device and the cloud are two groups of rectangles with a strip between them, and nothing says what crossed, in which direction, or that the reference measurement never leaves the cloud. A reader who looks only at the picture cannot tell this design from a PC that checks itself.

## Proposed change
Draw two lanes across the device edge.

The measurement lane leaves the agent's top edge, runs in the open row at y 10 to 13, drops through the gap at x 50 to 55, crosses the edge near y 20 and enters the verifier. It appears when `measurementsSent` rises. The verdict lane returns beside it into the result record and appears when a verdict has been issued and the step's regions show it coming back. Its end mark is a tick for `pass` and a cross for `fail`, from `offHostVerdict`.

The known-good block joins the verifier by a short line inside the cloud, with a closed end at the edge, so it is visible that the reference stays there. The self-report step draws nothing across the edge, only a small loop inside the PC.

## Implementation steps
1. Add a pure `lanes(state, previous)` helper that decides which lane is live, from `measurementsSent`, `verdictsIssued`, `offHostVerdict` and `activeRegions`.
2. Route from region edges and gaps, clear of the rotated device-edge label.
3. Send the console alert along its own short line when `consoleAlerts` rises.
4. Add the crossing to the accessible map description.

## Acceptance criteria
- At step 2 only the outward lane is live; at step 4 the return lane carries a tick; at step 8 it carries a cross.
- At step 6, the self-report, no lane crosses the edge.
- No lane starts or ends at the known-good block outside the cloud.
- Lanes cross no region label.
- `scripts/smoke.sh DellSafeBIOS` passes; no golden changes.

## Risks
At step 3 a verdict exists but has not returned, and at step 7 the last verdict is stale while a new measurement is out. The helper must use the step's regions, not only the counts. The offline-laptop scenario must show no crossing. DCI-336 draws digests inside the blocks and should not need this space.
