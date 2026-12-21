# IMP-121 DellPowerEdgeXE9680: draw the NVLink domain as one outline that stops at the chassis wall, and the eight NICs as the only lines through it

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeXE9680/frontend`

## Problem
The twin's idea is that the domain stops at eight GPUs. In `e2e/artifacts/DellPowerEdgeXE9680/phase-fuse.png` (taken one step after the fuse, NICs training) the telemetry reads "GPUs in NVLink domain 8 / 8", but the map shows eight separate dark GPU boxes and a lit NVSwitch with nothing joining them. `ChassisView.tsx` draws regions, labels and two captions and no connection of any kind. `gpusInDomain` and `nicsUp` are in every trace step and reach only the counters and charts. No line crosses the chassis wall either, so "inside" and "outside" look the same.

## Proposed change
When `gpusInDomain` is 8, one solid outline appears around the eight GPUs and the NVSwitch, labelled "one NVLink domain, 8 GPUs". A rail runs from the NVSwitch along the empty gutter between the two GPU rows (map y 27 to 29), with a short stub to each GPU. Before the fuse the outline is absent and the rail is a thin dashed line, meaning wired and not yet joined.

When `nicsUp` is 8, each NIC gets a short line that leaves its right edge, passes through the chassis outline and ends in an open arrow captioned "to the fabric". These are the only lines that cross the wall.

The rail and stubs show membership, not bandwidth, so they all have one width. The ninefold difference between NVLink and a NIC stays in the text.

## Implementation steps
1. Add a pure helper that returns the outline box, rail and stubs from the `gpu` and `nvswitch` regions, and the exit lines from the `nic-*` regions.
2. Give `ChassisView` optional `gpusInDomain` and `nicsUp` props; the anatomy and use-case pages omit them and draw as before.
3. Pass the same props on the tour stage so the `domain-stops-at-eight` stop shows the outline.
4. Unit-test the helper with 0 and 8.

## Acceptance criteria
- No outline on any step where `gpusInDomain` is 0; exactly one where it is 8.
- The outline contains every `gpu` region and the `nvswitch` region and no other region.
- Exactly `nicsUp` lines cross the chassis rectangle, and nothing else does.
- No new line crosses a label; `scripts/smoke.sh DellPowerEdgeXE9680` and `--keyboard` pass.

## Risks
The outline's right edge sits in the 2-unit gap before the host block, so its stroke must stay thin. The isometric view (`IsoMap.tsx`) is separate and would not show the outline; I did not check how much work that is.
