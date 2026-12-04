# 21. Pan, zoom and a minimap on the maps

- **Category:** Visual
- **Effort:** small (a day or two)
- **Status:** built 2026-12-03 — `usePanZoom` (`packages/twin-ui/src/components/panzoom/`) drives the tour's `camera` prop on all 90 narrative twins' maps: Ctrl or focus plus wheel, pinch, drag, plus, minus, arrows, a reset button and an overview that appears once zoomed, clamped to the map and to 8x. A tour takes the camera and the reader's view box comes back exactly when it ends, and reset returns exactly the default view box; both are tested in `e2e/keyboard.spec.ts`. Left out: the physics maps and GPU have no camera, and pinch has not been tried on a real touch screen.

## Problem

The tour moves a camera over the map, but outside the tour the reader cannot zoom. Dense maps (the 512-port fabric, the eight-GPU node with its 28 links) have labels too small to read.

## Proposal

Let the reader drive the same camera: wheel or pinch to zoom, drag to pan, a reset control, and a small overview showing the visible window.

## Design notes

- Reuse the tour's `camera` prop and `motion.ts` tween; the maps already accept a camera.
- Keyboard: plus and minus zoom, arrows pan when the map has focus and no region is selected.
- Clamp zoom so the map cannot be lost off-screen.

## Acceptance checks

- Starting a tour takes over the camera and restores the reader's view when it ends.
- Reset returns exactly the default view box.

## Risks and open questions

- Wheel zoom on a scrolling page traps the scroll; require focus or a modifier key.
