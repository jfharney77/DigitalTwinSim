# IMP-136 DellSecureConnectGateway: stop printing port labels over the firewall's name, and route the audit line round the policy cache

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** `DellSecureConnectGateway/frontend`

## Problem
The firewall is the object this twin is about, and its name is overprinted on every step. `PathView.tsx` places each active crossing label at the firewall's centre, and the rotated name "Customer firewall" is centred on the same strip. The held MQTT line (`mqtt-out`) is active on all twelve steps of the main trace, so "8443 · MQTT" always sits across the name. In `e2e/artifacts/DellSecureConnectGateway/step-9.png` the two run together, both in yellow, and "443 · session tunnel" crosses the strip lower down and touches the Global Access Server box.

The same drawing sends the `audit-read` arrow from the administrator straight through "Policy cache" to "Audit log", so the administrator appears to read the cache.

## Proposed change
Place the firewall's name in the longest stretch of the strip that no crossing arrow uses, about y 28 to 45 between the MQTT line and the session tunnel, at a size that fits it. The position comes from the flow geometry, so it is the same on every step.

Set each port label on the arrow just after it leaves the strip on Dell's side, on a small dark plate, two short lines if needed ("443" over "session tunnel"). The strip itself then carries only arrows and its own name.

Route `audit-read` through the gap under the policy cache: right from the administrator, along about y 15, up into the bottom of the audit log. Flows gain an optional list of bend points; the rest stay straight.

## Implementation steps
1. Add a pure `freeBand(firewall, flows)` helper and use it for the rotated label.
2. Move crossing labels to the right of the strip with a plate sized from the text.
3. Add a bend for flows whose straight segment would pass through another region, computed once, and draw the arrowhead on the last segment.
4. Test that no active label's box meets a region label's box on any step.

## Acceptance criteria
- No crossing label overlaps the firewall's name or the strip on any step of any scenario.
- No flow line passes through a region that is neither its source nor its target.
- The arrows still start and end at the same regions, so direction is unchanged.
- `scripts/smoke.sh DellSecureConnectGateway` passes.

## Risks
Only 5 units separate the strip from Dell's blocks, so "443 · alerts, telemetry" will need two lines. The general route-round rule may also change the dim device-to-gateway lines, which cross each other today; check those by eye.
