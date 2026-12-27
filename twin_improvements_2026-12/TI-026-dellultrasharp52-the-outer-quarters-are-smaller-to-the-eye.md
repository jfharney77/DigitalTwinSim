# TI-026 DellUltraSharp52: one 52-inch panel is not four equal monitors to the person in front of it, because text at the outer edge looks about two thirds as wide as text at the centre
- **Category:** Visual
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin proves the four regions have equal pixels. They do not have equal usefulness. The screen is 1.21 m along its curve with a 4200 mm radius. From 750 mm, the outer edge is 40 degrees off the centre line, 929 mm away and seen 32 degrees from square, so a character there subtends about 68 percent of the width and 81 percent of the height of the same character in the middle. A 4200R curve suits a seat 4.2 m away, not a desk.

## Current state
- `DellUltraSharp52/backend/app/engine.py`: `PANEL_PPI = 129.0`, width 6144, height 2560; `split()` returns pixel rectangles.
- `frontend` `DeskView` draws the panel flat from the front. Curvature appears as a product fact in text.
- Nothing models a viewer. DCI-187 and DCI-062 are about power and links.

## Proposed design
- Pure module `backend/app/viewing.py`: from panel width in pixels, ppi, radius and distance, return for any column its azimuth, distance, incidence angle and apparent character size relative to centre.
- `GET /api/viewing?distance_mm=&monitor=`: per region (from the current layout) the mean and worst apparent size, and the total horizontal field.
- UI: a top view drawn to scale (the arc, the eye, sight lines to each region edge) beside the desk page, with a distance slider of 500 to 1,200 mm, and under it each region with a sample character drawn at its apparent width.
- A flat-panel toggle at the same width shows what the curve buys, which at 4200R is small.
- The U3225QE (flat or curved per its page) uses its own radius.

## Implementation steps
1. Confirm the 4200R radius (already stated in the twin) and the 129 ppi arc width.
2. Write `viewing.py` and tests; endpoint; leveled prose; SVG; smoke route.

## Acceptance criteria
- At 750 mm the outer edge azimuth is 40.5 degrees and incidence 32 degrees, within 0.5.
- With distance equal to the radius, incidence is 0 at every column.
- Infinite radius reproduces flat-panel trigonometry.
- Relative size is 1.0 at the centre and falls monotonically to the edge for distances under the radius.
- Apparent size moves toward 1.0 as the distance grows.
- `GET /api/desk` is byte-identical for both monitors.

## Sources to confirm
- Geometry only; panel size from Dell's figures already in the twin. The 750 mm seat is an estimate and is the slider's default.
- Any legibility threshold (for example 16 arcminutes character height) needs an ergonomics standard that has been read; omit until then.

## Risks
- Viewers turn their heads, which removes part of the azimuth but not the extra distance. Say the figure is for a head facing the centre.
- IPS off-angle contrast shift is not modelled.
