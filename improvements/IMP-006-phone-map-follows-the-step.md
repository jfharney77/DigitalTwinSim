# IMP-006 On phones, frame the lit parts of a map so their labels can be read

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** L
- **Scope:** packages/twin-ui/src/components/panzoom, a11y/MapFrame

## Problem
The maps are drawn about 100 units wide and scaled whole into roughly 330 CSS px. In `e2e/artifacts/*/mobile/anatomy.png` and `mobile/tour.png` region names are a few pixels high: DellDataLakehouse's "Dell object storage" line, DellObjectScale's sixteen node labels, the GPU die in `GPU/mobile/sim.png`. A reader can pinch or press "+", but must then pan by hand every time the trace moves to other parts.

## Proposed change
On trace pages under 600 px the map opens framed on the step's lit regions (their bounding box plus a margin, never closer than the existing `MAX_ZOOM`), and re-frames as the step changes, using the camera tween the tour already has (a cut under reduced motion). Under the map a two-way switch reads "Follow the step" / "Whole map". Any manual pan or zoom switches to "Whole map" behaviour until the reader chooses Follow again. The existing minimap shows where the window sits. When nothing is lit, or the lit set spans most of the map, the whole map shows. Below the switch, the lit regions' names are listed as ordinary 14 px text, so a name is readable even when the frame must be wide.

## Implementation steps
1. Add a pure `frameRegions(regions, lit, bounds)` to `panzoom/camera.ts` with tests (empty set, one region, opposite corners).
2. Add a `follow` option to `usePanZoom`, on by default only under 600 px and only where the map receives an `active` set.
3. Render the switch and the name list from `PanZoomControls` / `MapFrame`.
4. Persist the choice in localStorage beside the other shared keys.
5. Pilot on DellPowerStore, DellObjectScale and DellDataLakehouse, then rebuild all.

## Acceptance criteria
- At 390 px, on a step lighting one or two regions of the pilot maps, their labels render at 10 px or more.
- Manual zoom is never overridden.
- Desktop and the tour are unchanged.

## Risks
A moving frame can disorient; the minimap and switch mitigate it. Steps that light the whole map gain only the name list.
