# IMP-009 Stop the tour camera slicing region names and map captions in half

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** packages/twin-ui/src/components/tour, twinkit/tour.py

## Problem
The tour moves the SVG viewBox to a box around the lit regions, and whatever falls outside is cut mid-word. `e2e/artifacts/DellPowerEdgeXE7740/dark/tour.png` shows a zone caption reduced to "- 1U, top" and the neighbouring labels cut at the left edge. `DellPowerEdgeT560/dark/tour.png` has its bottom caption ("FRONT - room air in ...") halved by the stage edge and starting "PONT". `DellIR7000/mobile/tour.png` cuts the rack manifold label at the top. The reader sees fragments and loses which zone the close-up is in.

## Proposed change
While the camera is inside the map, two things hold. First, partly visible region labels and captions are hidden, not sliced: a text whose box crosses the view edge fades out. Second, a small locator appears in the stage's lower-right corner: the existing minimap drawing with the camera window outlined, so the zone is still known. It fades with the camera tween and is absent on the whole-map view; under reduced motion it simply appears. Lit regions' labels are never hidden; if one would be cut, the camera box is widened to include that region.

## Implementation steps
1. In `TourPlayer.tsx`, after each tween settles, compare each map `<text>`'s bounding box with the camera box and toggle a class.
2. Widen the target box to contain every lit region (pure helper in `tour/motion.ts`, tested).
3. Reuse the minimap markup from `PanZoomControls.tsx`.
4. Add a browser check over every beat of XE7740, T560 and IR7000.

## Acceptance criteria
- At each settled beat of the pilot tours no visible map text crosses the stage edge.
- Every lit region lies wholly inside the view.
- The locator shows only when zoomed.

## Risks
Widening the box changes composition authored in `tour.py`; the tour tests' camera bounds apply to the data, not to this runtime widening. Text measurement per beat is cheap but should not run per frame.
