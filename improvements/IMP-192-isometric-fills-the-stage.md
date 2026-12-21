# IMP-192 Isometric view (twin-ui): frame the machine, not the headroom, and keep labels off the edges

- **Category:** Visual
- **Visual:** yes
- **Priority:** P3
- **Effort:** M
- **Scope:** packages/twin-ui/src/components/isometric/IsoView.tsx; R760, R760xa, XE9680, Vera Rubin NVL72

## Problem
In the isometric view the machine fills a fraction of its stage. `e2e/artifacts/DellPowerEdgeR760/isometric.png` leaves the top third of the picture and wide areas on both sides empty; `DellPowerEdgeXE9680/anatomy-isometric.png` is the same; in `DellPowerEdgeR760/isometric-tour-peel.png`, during the tour, the server covers roughly the middle 45% of the width.

`IsoView.tsx` reserves `headroom` for the highest lift the explode button could produce, always, so that the frame does not change when layers separate. The reader pays for that space in the ordinary view. The small scale then hurts the labels, which lie along the top faces: on the R760 "System board - PCH" and "Riser 1 - PCIe Gen5" run past their faces and "CPU 1" is crossed by its neighbour, while the larger GPU labels on the XE9680 stay readable.

## Proposed change
- The default frame fits the assembled machine, with the headroom it needs and no more. "Explode layers" widens the frame to the exploded height over 300 ms as the layers lift; under reduced motion both happen at once. The tour asks for the exploded frame only on beats that peel a layer.
- The viewBox is fitted to the projected outline of the visible blocks, not to the projected corners of the map.
- A label must fit its top face. It tries one line, then two, then a shorter size down to a floor. If it still does not fit, it is placed outside the machine on the nearer side with a thin leader line, in unskewed type.
- Labels of peeled blocks are hidden with the block.

Colours, regions and the note that heights are illustrative do not change.

## Implementation steps
1. Split `headroom` into assembled and exploded values and compute the frame from projected points.
2. Interpolate the viewBox with the existing camera tween.
3. Add a pure `placeLabel` helper with tests, using face length and an average character width.
4. Check the four twins that use `IsoView` at 1440 and 390 px.

## Acceptance criteria
- The assembled R760 spans at least 85% of the stage in one direction.
- No label's box crosses its own top face's outline unless it has a leader.
- Exploding never clips a layer.

## Risks
A frame that changes on explode loses the steadiness the original author chose on purpose. Leader labels can collide on the Vera Rubin tray, which I did not view. The photo key or tour may assume the present camera.
