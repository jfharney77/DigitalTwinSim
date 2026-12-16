# IMP-008 Keep flow-rate numbers off region names and off the edges of parts

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** packages/twin-ui/src/components/flowpath

## Problem
`FlowPath.tsx` puts each rate at the midpoint of the path's longest segment, 1.6 units above it, with no knowledge of the regions. Because these static numbers and arrowheads show under reduced motion, they land on parts. In `e2e/artifacts/DellAlienwareArea51/viz-page.png` "48 CFM" sits on the "Top fans" bar, "88 CFM" on the front fans and "56 CFM" on the bottom fans' corner. In DellExascale's viz-page "48,000 Gb/s" overprints the "Data server 1" box, and in DellConnectrixDCX7 "71 Gb/s" covers the port blade.

## Proposed change
Each rate is drawn as a small dark tag placed in clear space. Candidates are the midpoints of every segment, above and below (or left and right for vertical runs), plus the two ends; the first whose box touches no region rectangle and no earlier tag wins. If none is free, the tag goes to the map margin nearest the path with a thin leader line. The legend strip under the map already lists every path with its rate, so a tag that cannot be placed at all may be omitted safely. Colours stay those of the flow kind.

## Implementation steps
1. Add a pure `placeRateLabels(paths, regions, unit)` beside `FlowPath.tsx`, estimating text width from character count.
2. Pass the anatomy's regions into `FlowLayer` (callers already hold them); without regions keep today's behaviour.
3. Add unit tests with a path crossing a region.
4. Run `e2e/run_check.sh reduced_motion` on the ten components that have `flowpath-reduced-motion.png`, then the rest of the 26 files' components using `FlowLayer`.

## Acceptance criteria
- On Area-51, Exascale and Connectrix no rate tag's box intersects a region box or another tag (assert in the browser check).
- Tags stay inside the SVG viewBox.
- Moving markers are unchanged.

## Risks
Dense maps may have no free space, which pushes numbers to the margin. Width estimation is approximate; leave padding.
