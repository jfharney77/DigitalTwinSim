# IMP-144 DellPro14Premium: keep both management doors on the map, the Windows one broken and the other open

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPro14Premium/frontend`, path hops in `backend/app/anatomy.py`

## Problem
The repair works because one way in closes and another does not need Windows. `PathView.tsx` draws only the path named by `activePath`. At "failure" and "off" that is null, so the map shows no path at all at the moment the reader should see one door shut and the other unaffected. `inBandReachable` and `outOfBandReachable` carry exactly this and are not drawn.

The path is also routed through text. In `e2e/artifacts/DellPro14Premium/phase-repair.png` the dashed line crosses the words "Management server", both rotated labels of the router and the Wi-Fi block, and then the gap between "Embedded controller" and "AC adapter" on its way to the screen. `pathPoints()` joins region centres, which is why.

## Proposed change
Draw both routes on every step, in fixed lanes: in-band above, out-of-band below. A reachable door is a continuous line. A closed one is drawn thin and grey up to the block that stops it, with a short bar and gap there. During the failure the in-band line stops at "Windows + agent", and the out-of-band line carries on to the management engine. The route in use (`activePath`) is heavy; a route that is open but unused is thin.

Both lanes enter and leave each block at its edges, pass through the free lower part of tall blocks, and avoid every label's text box.

## Implementation steps
1. Replace centre-to-centre routing with explicit lane points per `ManagementPath`, kept as data.
2. Pass `inBandReachable` and `outOfBandReachable` to `PathView.tsx` and draw two paths with three states: in use, open, closed.
3. Derive the stopping block for in-band from its last hop, `windows`.
4. Add a small key: in use, open, closed.
5. Add a test that no path segment crosses a label's box.

## Acceptance criteria
- At the steps with `activePath` null, the map shows one closed and one open route.
- Route state matches both booleans on every step of the default trace and of the encrypted-drive and no-vPro scenarios.
- No route crosses a region label.
- `scripts/smoke.sh DellPro14Premium` and `--keyboard` pass; region rectangles are unchanged.

## Risks
Reachability also depends on AC power and on the network, so in scenarios where out-of-band is closed the bar must sit at the cause. If the trace does not name the cause, stop the line at the laptop's edge rather than guess. Changing hop data alters the anatomy golden.
