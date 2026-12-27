# DCI-121 Draw the chunk on DellObjectScale's ObjectPathView: three mirror copies on arrival, sixteen fragment pips dealt round the nodes, the doubled-up nodes ringed, and the half that moves when the cluster doubles

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

DellObjectScale's trace already computes where one chunk lives at every
step: three whole copies on three nodes while the chunk is open
(`mirror_nodes()`), sixteen fragments (12 data, 4 coding) dealt round the
cluster once it is sealed (`placement()`), and, when the cluster grows from
8 to 16 nodes, exactly half of those fragments moving (`fragments_moved()`,
30,000,000 of 60,000,000 in the trace). The counters print the totals, and
the node descriptions say in words that "each of the first eight nodes
holds two". `ObjectPathView` draws none of it: the sixteen node columns
light up or stay dark, and nodes 9 to 16 look exactly like nodes 1 to 8
from step 0, although they only join the cluster at step 9.

This item draws one sample chunk on the node columns: three outlined
"copy" bars during `put`, `shard` and `index`; sixteen small pips during
`encode` (two per node on eight nodes, data solid, coding hatched); a ring
and a "×2" badge on every node holding two fragments of the chunk, with a
caption "any 2 nodes may fail"; nodes 9 to 16 drawn hollow until they
join; and during `rebalance` the eight second-lap pips leaving nodes 1 to
8 for nodes 9 to 16 on short arcs, after which the rings go and the
caption reads "any 4 nodes may fail".

## Motivation

- The durability lesson is spatial and the map hides it. Node tolerance is
  2 on eight nodes and 4 on sixteen only because of how the sixteen
  fragments fall on the nodes (`node_losses_tolerated = 4 // max fragments
  on a node`). Two pips in one column make that division visible.
- The twin's honest cost of growth is that half the fragments move while no
  key changes (`keysChanged` stays 0). Showing which pips move, and that
  the namespace band above them does not change, is the picture of "data
  moves, the key does not".
- Mirroring on arrival is one of the corrections the README records
  (erasure coding happens after the chunk is sealed, off the write's
  critical path). Three whole-chunk bars that turn into sixteen pips make
  the order of operations readable.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `DellObjectScale/backend/app/engine.py`: `MIRROR_COPIES = 3`,
  `DATA_FRAGMENTS = 12`, `CODING_FRAGMENTS = 4`, `CHUNK_MB = 128`.
  `mirror_nodes(chunk, nodes)` returns `[(chunk + i) % nodes + 1 for i in
  range(3)]`; `placement(chunk, nodes)` returns the node of each of 16
  fragments, data first; `fragments_moved(chunk, before, after)` counts
  fragments whose node differs.
- Running the engine: steps 0 to 8 have `nodes = 8`, steps 9 and 10 have
  `nodes = 16`. `mirrorCopies` is 3 at steps 1 to 3 and 6 to 10, 0 at step
  4 (`encode`) and 5. `fragmentLossesTolerated` is 2 while mirrored, then
  4; `nodeLossesTolerated` is 2 until step 9, then 4. `fragmentsMoved` is
  30,000,000 at steps 9 and 10.
- For chunk 0 on 8 nodes, `placement` gives nodes 1 to 8 for fragments 1
  to 8, nodes 1 to 4 for data fragments 9 to 12, and nodes 5 to 8 for
  coding fragments 13 to 16. On 16 nodes fragments 9 to 16 sit on nodes 9
  to 16, so exactly fragments 9 to 16 move, one from each old node to the
  node eight places on. A batch of eight consecutive chunks moves 8
  fragments out of every old node and into every new node (checked by
  script), so the drawing of one chunk is representative.
- `DellObjectScale/backend/app/anatomy.py`: sixteen `datanode` regions
  `dn-1` to `dn-16` at `x = 3 + 5·(i − 1)`, `y = 38`, `w = 4.2`, `h = 15`.
  Their shared description already says nodes 9 to 16 "join the cluster in
  the rebalance step".
- `DellObjectScale/frontend/src/components/ObjectPathView.tsx` (265 lines)
  draws regions, links and the two captions, and accepts an `overlay` node
  drawn over the regions (used today only by the compare view's outlines).
  `App.tsx` renders it at lines 311, 379, 398 and 417.
- `ObjectState` in `frontend/src/types.ts` carries `nodes`, `mirrorCopies`,
  `fragmentsStored`, `fragmentLossesTolerated`, `nodeLossesTolerated` and
  `fragmentsMoved`, but no per-node placement.

## Proposed design

1. **Backend, one derived field.** Add `sample_chunk` to `ObjectState`:
   `{ mirrorNodes: number[], fragmentNodes: number[], movedFrom: number[] }`
   for the trace's first chunk (chunk 0; the later mirrored steps 6 to 10
   belong to the next key's new chunk, which this item leaves undrawn).
   `mirrorNodes` is `mirror_nodes(0, nodes)` while `mirrorCopies > 0` and
   the chunk is unsealed, else `[]`; `fragmentNodes` is
   `placement(0, nodes)` once `chunksSealed > 0`, else `[]`; `movedFrom` is
   the old node of each fragment that moved, on the rebalance step only.
   Emitting it from the engine keeps one placement function; the frontend
   never re-derives it.
2. **`frontend/src/chunkPips.ts`** (pure): `pipLayout(state, regions)`
   returns, per node, a list of pips `{ fragment, kind: "data" | "coding",
   x, y }` stacked from the bottom of the node column (pip 3.2 × 1.1, gap
   0.3), copy bars `{ x, y, w }` at the top of the column, a `doubled` set
   of nodes holding more than one fragment, and arcs `{ from, to }` for
   moving pips. It also returns `joined(node)`: `node <= state.nodes`.
3. **Layers in `ObjectPathView`**, passed through the existing `overlay`
   slot so the map's region drawing is untouched:
   - hollow node columns (dashed stroke, 40 % fill opacity) for nodes not
     yet joined, with "joins at rebalance" on the first hollow column;
   - copy bars in the chunk layer's colour during the mirrored steps;
   - pips in the `datanode` kind's text colour, coding pips hatched with a
     2-unit diagonal pattern;
   - a ring and "×2" badge on doubled nodes, and the caption "any
     {nodeLossesTolerated} nodes may fail" under the node row, read from the
     trace, not computed in the view;
   - during `rebalance`, eight arcs from node i to node i + 8 in the accent
     colour, and the caption "half the fragments move, no key changes"
     with `fragmentsMoved` and `keysChanged` from the trace.
4. **Legend chip** in `AnatomyPage`'s swatch list: "data fragment",
   "coding fragment", "whole copy".

## Implementation steps

1. Add `SampleChunk` to `models.py` and `types.ts`; emit it in `simulate()`;
   tests: `fragmentNodes == placement(0, nodes)` whenever sealed,
   `len(mirrorNodes) == mirrorCopies` while unsealed, `len(movedFrom) ==
   fragments_moved(0, 8, 16) == 8` on the rebalance step, and the golden
   digest updated with a note that only the new field changed.
2. Write `chunkPips.ts` with four Vitest cases on the real trace: step 1
   (three copy bars on n1 to n3, no pips), step 4 (16 pips, every one of
   n1 to n8 doubled, n9 to n16 hollow), step 9 (16 pips one per node, no
   doubled node, 8 arcs, each from n(i) to n(i + 8)), and a sum check (pip
   count equals `fragmentsStored / chunksSealed` on every sealed step).
3. Draw the layers through `overlay`; keep pips inside each column's
   rectangle (a Vitest bound check on all steps).
4. Add the swatches; run the repo's SVG contrast check (DCI-035's list)
   on the pip and caption colours; add `chunkPips` labels to the
   accessible map's region descriptions ("node 3: data fragments 3 and
   11").
5. Smoke-test the page at steps 1, 4, 9 and 10, and in the compare view.

## Acceptance criteria

- On every sealed step the number of pips drawn equals 16 and each pip sits
  in the column `placement(0, nodes)` gives for it.
- Steps 4 to 8 show two pips and a ring on each of n1 to n8, n9 to n16
  hollow, and the caption reads "any 2 nodes may fail"; steps 9 and 10
  show one pip per node on n1 to n16, no ring, and "any 4 nodes may fail".
- Step 9 draws exactly eight arcs, from n1..n8 to n9..n16, and the
  namespace band is drawn identically at steps 8 and 9.
- No region geometry changes (`test_anatomy.py` passes unchanged); the
  compare view and the tour camera still frame the map.

## Effort estimate

M (about 4 to 5 hours): one small engine field with three tests, one pure
layout helper with four Vitest cases, and three overlay layers in an
existing view. No physics changes.

## Risks

- The sixteen columns are narrow (4.2 units); sixteen pips at 1.1 units
  high fit two per column on eight nodes, but at small zoom the hatch may
  vanish. Fall back to a lighter fill for coding pips below 2 px.
- One chunk stands for 3.75 million. The caption must say "one chunk of
  3,750,000" so the reader does not take the pips for the whole cluster.
- Placement in the twin is round-robin and illustrative; Dell does not
  publish ObjectScale's placement algorithm. The node description already
  says so, and the legend should repeat it.

## Status history

- 2026-12-08: Proposed (catalog update 2026-12-08 08:00 ET).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend chunkPips.ts and ChunkOverlay.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
