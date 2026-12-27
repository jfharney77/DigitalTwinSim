# IMP-004 Move the phone zoom buttons off the diagrams they now cover

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** packages/twin-ui/src/components/panzoom, shell.css

## Problem
On phones every map has two 44 px squares floating over its top-right corner. `shell.css` (under 600 px) sets `min-height: 44px; min-width: 44px` on every `.app.dell button`, which overrides the 24 px height in `panzoom.css`. In `e2e/artifacts/*/mobile/anatomy.png` they hide real content: "Pixels - top 4" on DellAlienwareOLED39, the zone database and SANnav on DellConnectrixDCX7, the Iceberg table label on DellDataLakehouse, the PSU A block on DellPowerStore's power-on map and the panel label on Dell27Plus4K. The map is only about 330 px wide, so the pair takes roughly a quarter of its width.

## Proposed change
Under 600 px the zoom controls sit in their own row directly below the map, right-aligned, outside the SVG: "+", "−", and "Reset" once zoomed, each still a 44 px target, drawn as page-chrome buttons. The minimap, shown only when zoomed, stays in the map corner at its present size. Nothing overlays the drawing at rest. Desktop is unchanged.

## Implementation steps
1. In `panzoom.css` add a `max-width: 600px` block that makes `.tw-panzoom` `position: static`, a row, full opacity, with chrome tokens for the buttons.
2. `useAccessibleMap` / `MapFrame` place the controls; confirm `PanZoomControls` renders after the SVG so static flow puts it below. Keep the minimap absolutely positioned on its own.
3. Check the tour stage, which has its own dark ground, and give the row a matching ground there.
4. Add to the smoke spec's mobile block: the bounding box of `.tw-panzoom-buttons` must not intersect the map SVG's box.

## Acceptance criteria
- At 390 px no anatomy, trace or tour map is overlapped by a zoom button.
- Buttons still measure at least 44 by 44 px.
- Desktop screenshots are unchanged.

## Risks
A few twins may style their map frame with a fixed height that assumes no row below; the all-component mobile smoke run will show them.
