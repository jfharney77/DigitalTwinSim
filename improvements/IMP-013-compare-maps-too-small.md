# IMP-013 Make side-by-side compare maps big enough to read

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** packages/twin-ui/src/components/compare, the 10 frontends with CompareView

## Problem
`CompareView` puts the two maps next to each other inside the card left of the 320 px side column. In `e2e/artifacts/DellDataLakehouse/compare.png` (1440 wide) each pane is about 500 px, the maps' region labels are unreadably small, and the difference between the designs is carried by a thin pink dashed outline on two blocks. The sentence explaining the outline sits below in small text.

## Proposed change
A two-way switch above the panes: "Side by side" and "Stacked". Stacked is the default below 1600 px: the two maps one above the other at full card width, roughly doubling their scale, with the pane title and step on each. In both layouts each differing block carries a numbered-free callout chip next to it naming what changed (for example "Warehouse copy: loaded first"), taken from the right-hand anatomy's label, and the chips disappear on phones where the present one-map switch stays. Hovering or focusing a chip highlights the block in both maps.

## Implementation steps
1. Add the layout switch to `CompareView.tsx` and `compare.css`, remembered in localStorage.
2. Extend `diffRegions` output with the label to show; draw chips as SVG text in `DiffOutline` with a dark backing.
3. Place chips above the block, falling below when near the top edge.
4. Check the other nine users of `CompareView`.
5. Update the `compare.png` smoke routes and add a width assertion.

## Acceptance criteria
- At 1440 px, stacked panes render each map at least 850 px wide.
- Every differing block has a visible chip in the right-hand map that does not leave the viewBox.
- Phone behaviour is unchanged.

## Risks
Stacked layout pushes the telemetry and second map further apart; both maps may not fit one 900 px viewport for tall maps. Chip placement can collide on maps with adjacent differences.
