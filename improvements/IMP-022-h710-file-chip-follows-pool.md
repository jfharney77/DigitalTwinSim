# IMP-022 DellPowerScaleH710: the file chip covers the pool name during the tour

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellPowerScaleH710/frontend`

## Problem
On the trace page the white file chip "pass-0417.h5" sits in the gap between the namespace bar and the pool headers (`e2e/artifacts/DellPowerScaleH710/file-trace-step-last.png`). In the tour it does not: `tour-signature.png` shows the chip lying across the middle of the "Hybrid pool: 4 nodes" header, hiding most of the name of the pool the narration is about.

In `DellPowerScaleH710/frontend/src/components/ClusterView.tsx` (around lines 293-325) the chip and its stem are positioned from the raw anatomy coordinates of the namespace and pool. The regions themselves are drawn through `regionLook`, which translates them when the tour peels layers; the chip ignores it. That is the likely cause of the drift, inferred from the code and the screenshot rather than traced in a debugger.

## Proposed change
The chip belongs to the pool header: it takes the pool region's `regionLook` offset and opacity, and the stem takes the namespace's offset at its top and the pool's at its bottom, so it stays attached when layers separate. The chip also gets its own reserved band: it is drawn overlapping the top border of the pool header like a tab, never over the header's text line. When the policy moves the file, the existing CSS slide is kept; under reduced motion it jumps.

## Implementation steps
1. In `ClusterView.tsx`, read `regionLook?.(namespace.id)` and `regionLook?.(fileHome.id)` and apply `dx`, `dy` and opacity to the chip group.
2. Move the chip's y so that its bottom edge is above the pool label's cap height.
3. If the gap is too small for a tab, lower the pool row by one unit in `backend/app/anatomy.py`.
4. Add a unit test that renders the view with a non-zero `regionLook` and checks the chip's transform.

## Acceptance criteria
- At every tour step that shows a file, the chip's rectangle does not intersect any pool label's box.
- With `regionLook` returning an offset for the pool, the chip moves by the same offset.
- `scripts/smoke.sh DellPowerScaleH710 -- --grep tour` passes and the screenshot shows the full pool name.

## Risks
Other twins may hang chips or gauges from raw coordinates and have the same drift; a quick grep for `regionLook` in views with overlays is worth doing while here, but is not part of this item.
