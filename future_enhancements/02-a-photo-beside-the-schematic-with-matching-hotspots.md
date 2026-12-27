# 02. A photo beside the schematic, with matching hotspots

- **Category:** Real images
- **Effort:** medium (about a week)
- **Status:** built 2026-11-27 — `PhotoKey` in `packages/twin-ui`, optional `hotspots` on the anatomy `Photo` model, `tools/hotspot_editor.html`. Three pilots, not two: `DellPowerStore`, `DellAlienware` and `DellPowerEdgeR760`, each with a hotspot test and an `anatomy-photo-key` smoke route. The 3:1 contrast of the outline is argued in the component's comment (dark under light), not measured by a test.

## Problem

The anatomy maps are stylised on purpose, but a reader who has never seen the machine cannot tell which rectangle is the fan wall. Where a real interior photo exists the twin shows it as a decoration, not as a key to the drawing.

## Proposal

Add a `PhotoKey` component to `packages/twin-ui`: the real photo and the schematic side by side, with each anatomy region carrying an optional polygon in photo coordinates. Hovering a region in either view outlines the same part in the other.

## Design notes

- Extend the anatomy `Photo` model with `hotspots: list[{regionId, points}]` in normalised 0–1 coordinates; the field is optional so no existing twin changes.
- Author hotspots with a small local tool (`tools/hotspot_editor.html`) that loads a photo, lets you click a polygon and pick a region id, and prints the JSON.
- Pilot on `DellPowerStore/` and `DellAlienware/`, which already ship local photos.

## Acceptance checks

- A test asserts every hotspot's `regionId` exists in the anatomy and every point lies inside the unit square.
- Keyboard focus on a region outlines its hotspot; the outline meets 3:1 contrast against the photo.
- The smoke manifest gains one route that checks the photo and its credit are visible.

## Risks and open questions

- A photo of one configuration can mislead about another; caption each with the exact model and configuration shown.
