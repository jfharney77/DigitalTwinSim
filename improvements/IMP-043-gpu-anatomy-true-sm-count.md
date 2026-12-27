# IMP-043 GPU die anatomy: draw as many SM tiles as the cluster's label says

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S (<2 h)
- **Scope:** GPU/backend/app/anatomy.py, GPU/frontend (AnatomyView.tsx, types.ts)

## Problem
`ComputeTexture` in `GPU/frontend/src/components/AnatomyView.tsx` (lines 27-28) picks the number of tiles from the block's size: `round(iw / 4.4)` by `round(ih / 4.4)`. On the H100 page (`e2e/artifacts/GPU/anatomy-compare.png`) every cluster is labelled "GPC · 18 SM" and draws 16 squares, so a reader who counts finds 128 SMs where the text beside it says 144. The same rule serves labels of 12, 16 and 20 SM and "38 CU" in `anatomy.py`, so the tiles cannot track the counts.

## Proposed change
- Each compute region carries a `units` count (SMs or CUs) as data.
- The renderer draws exactly that many tiles in the grid that best fits the block's aspect (18 as 3 x 6, 20 as 4 x 5, 38 as a 4-wide grid with a short last row).
- Below the map, one line: "Each small square is one SM: 144 on the full die, 132 enabled on H100 SXM". No particular square is greyed as disabled, because which ones are fused off is not stated in the repo.
- In the die-comparison view both dies use the same tile size, so more SMs looks like more tiles.

## Implementation steps
1. Add `units: int | None = None` to `DieRegion` and set it in the compute-row helpers in `anatomy.py`.
2. Mirror it in `types.ts`; rewrite `ComputeTexture` to take a count and fall back to the current geometry rule when absent.
3. Add a backend test: the sum of `units` over compute regions equals each die's full-die unit count, and each label's number matches its region.
4. Accept the GPU golden digests with the reason.

## Acceptance criteria
- H100 shows 144 tiles, 18 per cluster.
- Every die passes the sum test.

## Risks
Some dies may have no published full-die figure in the data; leave `units` unset there and say the squares are schematic.
