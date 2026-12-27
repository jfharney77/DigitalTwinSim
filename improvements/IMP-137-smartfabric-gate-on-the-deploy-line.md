# IMP-137 DellSmartFabricManager: draw the deploy gate, shut until a current reading matches, and stop drawing a fixed cable as still wrong

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellSmartFabricManager/frontend`

## Problem
The signature is "checked before pushed". The check is drawn and the thing it controls is not: `deployAllowed` appears as "deploy gate: shut" in telemetry and nowhere on the map. The Deployment block joins the management strip by the same dashed line whether the push is forbidden or under way.

The cable colours also mix two facts. `FabricView.tsx` places each cable where it really is (`cabledSpine`) and colours it by the manager's last reading (`status`). In `e2e/artifacts/DellSmartFabricManager/phase-validate.png`, stepped on to "Two cable ends moved by hand", telemetry says "links miscabled (on the cables) 0" while two correctly placed cables are red and dashed. The caption calls the reading stale; the drawing calls the cables wrong.

## Proposed change
Put a gate on the line between Deployment and the management strip: a short bar across the line when `deployAllowed` is false, turned parallel to it when true. One word beside it, "shut" or "open". When shut for a known reason, the word becomes "shut: 2 links differ" or "shut: reading is old", from `linksMismatched` and `validationStatus`.

A cable whose last reading was a mismatch, but which now sits where the blueprint puts it, gets its own look: amber, dash-dot, with a small "not re-read" tag at the leaf end. Red is kept for a cable that is really in the wrong place. After the second validation both turn green and the gate opens in the same step.

## Implementation steps
1. Add a pure `linkLook(link)` helper comparing `cabledSpine`, `cabledPort`, the blueprint fields and `status`.
2. Pass `deployAllowed`, `validationStatus` and `linksMismatched` to `FabricView` and draw the gate.
3. Put the gate's state in the Deployment region's accessible name.
4. Check the hand-fix scenario's flapping and shut ports still take priority.

## Acceptance criteria
- Red cables equal `linksActuallyMiscabled` once a validation has run.
- The gate is open on exactly the steps where `deployAllowed` is true.
- At `recable`, two amber cables, no red, gate shut.
- Gate and tag clear every label; `scripts/smoke.sh DellSmartFabricManager` passes.

## Risks
Before the first validation the two crossed cables are drawn crossed in neutral grey, which is right: nobody has looked. Keep that. The line between Deployment and the strip is about 5 units long, so the reason text may have to sit under it.
