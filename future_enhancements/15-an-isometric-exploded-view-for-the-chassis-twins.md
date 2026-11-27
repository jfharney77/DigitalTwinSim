# 15. An isometric exploded view for the chassis twins

- **Category:** Visual
- **Effort:** large (several weeks)
- **Status:** proposed

## Problem

The chassis floorplans are top-down rectangles. Stacked parts (a riser over a board, a GPU tray over a host tray, cold plates on processors) are flattened into neighbours, and the tour's layer peel only fades them.

## Proposal

Add an optional isometric projection: regions become extruded boxes with a height and a layer, and the tour's layer reveal lifts upper layers away instead of fading them.

## Design notes

- Add `z` and `height` to region models as optional fields; a twin with neither renders exactly as today.
- Project in SVG with a fixed isometric matrix; no WebGL, so the static build and the smoke tests are unaffected.
- Pilot on `DellPowerEdgeR760`, `DellPowerEdgeXE9680` and `NvidiaVeraRubinNVL144`.

## Acceptance checks

- The top-down view remains the default and is pixel-identical to today's for twins without `z`.
- Hit targets in the isometric view match the visible faces (a click test on three regions).

## Risks and open questions

- Occlusion hides rear parts; the exploded state must be reachable without the tour.
