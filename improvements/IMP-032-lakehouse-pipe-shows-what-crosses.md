# IMP-032 DellDataLakehouse: make "Network: what crosses" show how much each source sends

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellDataLakehouse/frontend`

## Problem
The network block is labelled "Network: what crosses" and is empty. In `e2e/artifacts/DellDataLakehouse/step-9.png` every worker connects to every source with the same thin line, twelve or so crossing lines through the block, so the source that filters for itself and the one that ships every row look identical. The data exists: the API serves a per-source `SourceLedger` (`rowsM`, `pushdown`, `rowsMovedM`, `movedGb`), already held in `App.tsx` as `ledger`, and the trace has `movedToEngineGb` rising 48, 48.32, 138.32 and `rowsLeftAtSourceM`.

## Proposed change
Replace the mesh across the network strip with one ribbon per source, from the source's left edge through the network block to the worker column, where a single bracket gathers the four workers. Ribbon thickness is proportional to that source's `movedGb`, with a 1-unit floor and a marker when the floor applies. Each ribbon appears at the scan step that reads its source and stays. Its value is printed on it ("48 GB").

On the source side of each table block, a short bar splits rows into "stayed" (hollow) and "sent" (solid), from `rowsLeftM` and `rowsMovedM`, so the source with no pushdown is solid end to end. The total under the network block reads "138 GB crossed, 0 GB copied", using the existing fields. Thickness, hollow versus solid and the printed numbers carry it without colour. Ribbons grow over 300 ms; under reduced motion they appear at full width.

## Implementation steps
1. In `QueryPathView.tsx`, accept the ledger and current step; replace the worker-to-source `<line>` mesh with ribbons.
2. Put the width scale in a pure helper with a unit test.
3. Map each ledger row to its region by `regionId`; decide which scan step reveals each from the step's active regions.
4. Check the compare view, which reuses this component with its own captions.

## Acceptance criteria
- Ribbon widths are in the ratio of `movedGb`, except where floored and marked.
- The printed values sum to the step's `movedToEngineGb` at the end of the scan.
- No ribbon before the first scan step.
- `scripts/smoke.sh DellDataLakehouse` passes.

## Risks
The ledger's `movedGb` is the final per-source total; partial scan steps (750 of 2,158 splits) need either a per-step, per-source field from the engine or ribbons that appear only once a source completes. The object store block has no ledger row and gets no ribbon.
