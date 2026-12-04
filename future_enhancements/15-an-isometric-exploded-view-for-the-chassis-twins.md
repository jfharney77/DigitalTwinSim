# 15. An isometric exploded view for the chassis twins

- **Category:** Visual
- **Effort:** large (several weeks)
- **Status:** built 2026-12-03 — `IsoView` and `IsoSwitch` in `packages/twin-ui/src/components/isometric/` draw an anatomy whose regions carry optional `z` and `height` as extruded boxes under one fixed SVG matrix, with an Explode button that needs no tour; in a tour the peeled layers lift. Adopted on `DellPowerEdgeR760`, `DellPowerEdgeXE9680` and `NvidiaVeraRubinNVL72` (the renamed NVL144), on the anatomy page and the tour; `e2e/run_check.sh isometric <Twin>` runs the hit-target and click checks. Every `z` and `height` is illustrative and the view says so; the footprints are still the flat map's, so parts are raised but not restacked over one another, and the trace page stays top-down.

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
