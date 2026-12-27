# IMP-134 DellIDRAC: put the powered-off host on the map and wire the controller to everything it reaches

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellIDRAC/frontend`, `DellIDRAC/backend/app/engine.py`

## Problem
The one idea is a computer that boots while its server stays off. The server is not on the map. `e2e/artifacts/DellIDRAC/deeplink-phase.png` shows thirteen blocks, no lines, and a caption at bottom left reading "HOST SIDE, sideband buses". `BlockView.tsx` draws no connection between any two blocks, so the sideband buses, which are wires, look like storage boxes, and at "Sideband buses come up" three boxes light with no sign of what they join. That the host is off is said in a sentence beside the map. `hostPowered` exists on `BringUpState` for the firmware scenario; the main trace leaves it unset.

## Proposed change
Add a narrow dark strip along the left edge of the drawing for the host, with a dashed outline and the words "Host server: off". In the scenarios where the host runs it is solid and reads "on".

Draw wires from the SoC to each block it serves: left to the three sideband blocks, down to flash, Root of Trust, monitoring and standby power, up to the DRAM, right to the four outside interfaces. Each sideband block has a second wire on to the host strip. A wire is thin and dashed until both its ends have been lit in this run, then solid, and accent-coloured while both are lit now.

By the last step the controller has a full set of solid wires, all the sideband ones end at a box that is still off, and the idea is visible without a word of text.

## Implementation steps
1. Set `host_powered=False` on every main-trace step, or have the frontend map a missing value in the bring-up trace to off; prefer the field, and accept the golden with the reason.
2. Add a pure helper that builds the wires from region kinds and the set lit so far.
3. Widen the drawing's left margin for the strip and adjust the camera mapping to match.
4. Pass the state in the firmware, memory and predictive scenarios.

## Acceptance criteria
- The strip reads "off" on all fourteen main-trace steps.
- At step 6 exactly the three sideband wires and their host legs carry the accent.
- No wire crosses a block or label.
- Tour framing is unchanged on existing stops; `scripts/smoke.sh DellIDRAC` and `--keyboard` pass.

## Risks
The README and tests hold the main trace's wire format fixed while the scenario fields are unset, so step 1 needs an owner's yes; the frontend mapping avoids it. Wires show reach, not board routing, and the caption should say that.
