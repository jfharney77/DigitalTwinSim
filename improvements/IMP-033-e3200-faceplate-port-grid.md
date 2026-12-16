# IMP-033 DellPowerSwitchE3200: draw the front panel as ports that light when their devices have power

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerSwitchE3200/frontend`

## Problem
The switch's interest is what hangs off it. On the boot map (`e2e/artifacts/DellPowerSwitchE3200/boot-step-last.png`) "Access ports · front panel" is one narrow blank strip with a rotated label, and the PoE subsystem beside it is a tall blank box. The twelve powered devices the trace assumes (`backend/app/reload.py`, `device_groups()`: access points, cameras, phones and a small device) are not visible, so the jump in `powerWatts` at PoE delivery and the reload scenario's `devicesPowered` and `devicesUp` are numbers only.

## Proposed change
Inside the access-port strip, 48 small port cells in two columns of 24. Twelve of them are occupied, each with a one-letter glyph (A access point, C camera, P phone, S small device) in faceplate order. A cell has three states: dark outline (no power, no link), half filled (power delivered, device still booting), solid (device up). Unoccupied ports stay as faint outlines. A short key sits under the map.

On the boot trace the twelve cells change from dark to half at the PoE step and to solid at forwarding. In the reload scenario they follow `devicesPowered` and `devicesUp` through the outage, so a reader sees phones and access points go dark and come back at different times. From the PoE box a thin bar labelled with watts fills toward the ports.

Fill level and glyph carry state without colour; transitions are 200 ms and instant under reduced motion. The strip's label moves above it, horizontal.

## Implementation steps
1. Expose the ordered device list from `reload.py` on the boot and reload responses, if it is not already served.
2. Add a pure helper mapping step and devices to 48 cell states.
3. Render the cells in `ChassisView.tsx`; widen the port region in `anatomy.py` only if cells fall below 1 unit.
4. Test the helper over both traces.

## Acceptance criteria
- Exactly 12 cells are ever non-empty, with the group counts from `device_groups()`.
- Powered plus up cells match `devicesPowered` and `devicesUp` on each reload step.
- All cells dark at AC disconnected.
- `scripts/smoke.sh DellPowerSwitchE3200` passes, including `#tour`.

## Risks
The placement of the twelve on particular ports is illustrative and the key should say so. The front panel differs between the three models the anatomy mentions; the drawing is the 48-port layout.
