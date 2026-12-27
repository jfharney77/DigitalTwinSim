# IMP-170 DellThunderboltDock: route the dock's wires between the blocks, so power no longer seems to feed the Wi-Fi

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellThunderboltDock/frontend/src/components/DockView.tsx`, `budgets.ts`, tests

## Problem
`DockView.tsx` joins two blocks with one straight line, drawn under the blocks. Where a third block lies between them the line disappears behind it and comes out the other side. `e2e/artifacts/DellThunderboltDock/step-11.png` shows the result. The thick bar from the 330 W adapter meets the right side of "Management + Wi-Fi" and another leaves its left side, so the dock's management chip appears to take in 314 W and pass it on. The router's lines to the USB hub, the Thunderbolt ports and Ethernet vanish behind the DisplayPort and HDMI blocks, which then seem to be daisy-chained. DCI-276 made the power lines as wide as their watts, which made the wrong reading stronger.

## Proposed change
Use right-angled routes through the gaps the layout already has. Adapter power runs above the management block and down into the power stage. Data leaves the router into the gap at x 46 to 50. Displays connect straight across from there. The USB hub, Ethernet and Thunderbolt ports are reached along the open row at y 16 to 20 and down the gaps at x 60 to 62 and 72 to 74. The power stage feeds the Thunderbolt ports down the x 60 to 62 gap.

Every wire stays visible from end to end, so each port has one traceable parent. Widths, colours and dashes keep their meaning.

## Implementation steps
1. Add a pure `route(edge, regions)` helper that returns points; keep `ends()` for pairs with nothing between them.
2. Offset wires that share a gap by their drawn widths.
3. Draw polylines with `fill="none"` in `DockView.tsx`.
4. Add a unit test that checks every segment against every unrelated region rectangle, at the widest watts in the trace.

## Acceptance criteria
- No wire segment passes over or under a block it does not connect to, at any of the 13 steps.
- Wires sharing a gap do not overlap.
- Line widths equal those DCI-276 computes today.
- The battery-full step still shows the thinner adapter line.
- `scripts/test_frontends.sh` and `scripts/smoke.sh DellThunderboltDock` pass; no golden changes.

## Risks
The x 60 to 62 gap is only 2 units wide and must hold a power and a data line; if the widths do not fit at step 11, send the data line down the x 72 to 74 gap. Region positions stay fixed because the tour cameras use them.
