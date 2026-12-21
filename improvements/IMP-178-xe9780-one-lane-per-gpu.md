# IMP-178 DellPowerEdgeXE9780: route each GPU's road to its own port around the other GPUs

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellPowerEdgeXE9780/frontend/src/components/NodeView.tsx`, `nodeGlyphs.ts`, tests

## Problem
DCI-156 drew a lane from each GPU to its own network port, to show that no slot is crossed. `NodeView.tsx` draws each hop as a straight line between block centres. The GPUs stand four in a row, so the lane from GPU 1 passes over GPUs 2, 3 and 4 and the NVLink block on its way out. In `e2e/artifacts/DellPowerEdgeXE9780/step-7.png` eight lanes and eight NVLink lines fan through the boxes and cannot be told apart. The tag says "0 PCIe slots crossed" while the drawing shows lanes crossing seven other parts. The claim worth reading, one GPU to one port, cannot be traced by eye.

## Proposed change
Give each lane a right-angled route through space that is already empty. GPUs 1 to 4 leave by their top edge into the band between the host and the GPU tray (y 19 to 24). GPUs 5 to 8 leave by their bottom edge into the band above the power supplies (y 58 to 61). Both groups pass the NVLink block without touching it, turn into the gap at x 67 to 69, and enter their own network adapter from the left.

The lanes are nested so that none cross: the GPU nearest the ports takes the inner track. NVLink lines keep their present place and become the only lines inside the GPU area.

## Implementation steps
1. Add a pure `lanePoints(lane, regions)` helper in `nodeGlyphs.ts` that assigns tracks by distance.
2. Draw polylines of about 0.35 units in place of the 1.3-unit translucent strokes, and reuse the points for the thin "fabric" links.
3. Make the dead-port scenario's `detourPoints` join the new lanes.
4. Test every segment against every region rectangle, and every pair of lanes for crossings.

## Acceptance criteria
- No lane passes over a GPU, the NVLink block or a slot.
- No two lanes cross or share a track.
- Each lane still lights hop by hop from `activeRegions`.
- The dead-port scenario shows the broken lane and its detour without overlap on a label.
- `scripts/test_frontends.sh` and `scripts/smoke.sh DellPowerEdgeXE9780` pass; no golden changes.

## Risks
The lower band is 3 units for four lanes, and the "0 PCIe slots crossed" tag sits at its right end; keep lanes left of x 69. The gap at x 67 to 69 holds up to four verticals from each side, so tracks are about 0.4 units apart. This is a schematic route, not the board's copper, and the caption should say so.
