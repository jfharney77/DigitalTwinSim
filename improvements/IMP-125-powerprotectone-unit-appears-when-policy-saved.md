# IMP-125 DellPowerProtectOne: leave the storage units empty until a policy makes them, and draw the policy making them

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPowerProtectOne/frontend`

## Problem
The signature step is "The policy makes its own storage unit". On the map nothing is made. `PlatformView.tsx` draws `su-policy` and `su-open` as finished solid boxes from step 0, although the trace's `storageUnits` is 0 until step 5, then 1, then 2 from step 7. There is also no line between the policy engine and the unit it creates: the spokes run only from the control plane down to each engine block. In `e2e/artifacts/DellPowerProtectOne/phase-provision.png` (the step after provisioning) a lit storage unit sits under the store with no sign of where it came from.

The same file draws spokes at each engine block's centre, behind the middle row. In that screenshot the line to the scheduler enters the top of "Dashboard and anomaly detection" and leaves the bottom, as if the dashboard drove the scheduler.

## Proposed change
A storage unit that does not exist yet is a dotted, unfilled slot with the text "not created". At step 5 `su-policy` becomes a solid box and a line appears from the policy engine to it, running down into the empty band under the engine row and up to the unit's left edge, with an arrowhead and the words "made by the policy". The line stays, thin, on later steps. `su-open` becomes solid at step 7; it is made for the backup tool, so it gets no policy line.

Reroute the control spokes that would pass behind a middle-row block through the gaps between those blocks.

## Implementation steps
1. Pass `storageUnits` to `PlatformView`; map 1 to `su-policy` and 2 to both, in a pure helper with a test.
2. Draw the slot style and the policy line.
3. Route each spoke through the nearest free gap in the middle row.
4. Check the compare view, which reuses this component with another anatomy.

## Acceptance criteria
- Solid storage-unit boxes equal `storageUnits` on every step.
- The policy line exists on every step from 5 and on none before it.
- No spoke passes behind `access`, `dashboard` or `updater`.
- `scripts/smoke.sh DellPowerProtectOne` passes and region geometry is unchanged.

## Risks
`storageUnits` is a count, so the mapping to named units is the frontend's. If the trace ever creates them in another order the backend should list ids instead. The dotted slot must look different from the dashed "Second console (not here)", which is never built.
