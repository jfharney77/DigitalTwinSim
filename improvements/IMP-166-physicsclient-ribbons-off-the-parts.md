# IMP-166 PhysicsClient: route the power ribbons around the battery, memory and palm rest instead of across them

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `PhysicsClient/frontend/src/components/DeviceView.tsx`, its tests

## Problem
DCI-101 added ribbons from the supply bar under the map to the CPU, GPU and NPU. Each one is a straight vertical drop, drawn over everything between. `e2e/artifacts/PhysicsClient/sim.png` shows two white lines running the height of the laptop, through the Battery block and the "Skin (palm rest / underside)" strip. They read as a wire from the processor into the battery. `ribbonAnchor` in `DeviceView.tsx` (around line 140) chooses among three x positions to miss the labels, but it never tries to miss the blocks, and on the laptop map it cannot: the battery spans x 14 to 68 and the skin strip spans the whole width.

## Proposed change
Route each ribbon through the empty gutters. From the zone's bottom edge it turns into the horizontal gap under that row, runs to a free column, and goes down to the bar. On the Alienware laptop map the free column beside the battery is x 68 to 74.

The skin strip has no gap, because it is the full width of the machine. There the ribbon is drawn behind the strip and reappears below it, which is also physically the right reading. Ribbon width and colour keep their present meaning, and the reversed colour while the battery helps is unchanged.

## Implementation steps
1. Add a pure `ribbonRoute(zone, regions, targetX)` helper that returns an orthogonal path and reports any block it must pass behind.
2. Draw ribbons after the background and before the zones, so a pass-behind is automatic.
3. Space ribbons sharing a column by their widths plus a small gap.
4. Run the helper against all four device maps (`aw-laptop`, `promax`, `aw-desktop`, `aio`) in a unit test.

## Acceptance criteria
- On every device map, no ribbon segment lies over a block other than the skin strip, where it passes behind.
- No two ribbons overlap.
- Each ribbon still ends on its own engine and its own bar segment.
- Width still follows the watts, checked by the existing tests.
- `scripts/test_frontends.sh` and `scripts/smoke.sh PhysicsClient` pass; no golden changes.

## Risks
The desktop map is the tight one: the skin column sits at x 12 to 20 and the GPU is 48 wide. If no gutter exists, the rule should be "behind", never "across". With the photo underlay on, lines behind a translucent zone may still show through; check that view by eye.
