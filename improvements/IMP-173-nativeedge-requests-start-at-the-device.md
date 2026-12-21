# IMP-173 DellNativeEdge: draw the connection starting at the device, so "pulled, not pushed" is visible

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellNativeEdge/frontend/src/components/PlatformView.tsx`

## Problem
The provision step is called "OS and platform software land: pulled, not pushed", and the onboarding story depends on the device calling out, because a new site has nothing listening. `PlatformView.tsx` draws no connection of any kind. In `e2e/artifacts/DellNativeEdge/onboard.png` and `tour-signature.png` four devices, a tall WAN strip and the Orchestrator light up together, and the direction exists only in the caption. A reader who knows ordinary remote management will assume the Orchestrator reached in.

## Proposed change
Draw one lane per device from its right edge, across the WAN strip, to the block it is talking to. Each lane has two parts: a thin request line with an arrowhead pointing away from the device, and beside it a thicker return line pointing back.

At the attest step the request goes to the identity block and nothing returns yet except the answer. At provision, the request goes to the Orchestrator and the thick return carries the software. In the blueprint and workload steps the Orchestrator's links to the blueprint and catalog blocks light inside the platform. No lane ever begins at the platform and ends at a device without a request beside it.

Before power-on there are no lanes. A device listed in `failedEndpoints` gets a request line that ends in a cross at the identity block.

## Implementation steps
1. Add a pure `lanesFor(state)` helper keyed on `phase`, `activeRegions`, `trustEstablished` and `failedEndpoints`.
2. Enter the WAN strip away from its rotated label, at each device's own row.
3. Draw lanes over the strip and under the blocks.
4. Cover the attestation, voucher and bad-WAN scenarios in unit tests.

## Acceptance criteria
- Every return line has a request line from the same device on the same step.
- No lane exists while the crate is closed, and none reaches the Orchestrator before `trustEstablished`.
- A failed device is distinguished by a cross, not only by colour.
- Lanes cross no label.
- `scripts/test_frontends.sh` and `scripts/smoke.sh DellNativeEdge` pass; no golden changes.

## Risks
Four devices with two lines each may look busy; if so, merge them into one trunk after the WAN strip. The managed step lights everything, so limit it to telemetry out and policy back. DCI-261's strip already says who acted and stays below the map.
