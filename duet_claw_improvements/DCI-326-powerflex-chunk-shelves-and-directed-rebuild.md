# DCI-326 Draw the chunks on DellPowerFlex's ClusterView: a ten-slot shelf of copies in every node, the ten chunks left with one copy when node-6 dies, each survivor sending exactly two of them in a directed rebuild mesh, and the twelve-slot shelves that show why the pool had to keep a sixth of its space free

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

`ClusterView` already draws the architecture: client-to-node lines with
nothing between them, and, during the rebuild, an undirected arc between
every pair of live nodes. What it cannot show is the thing the arcs are
for. The engine says protection drops to 68 % when `node-6` dies and
climbs back through 89 % to 100 %, but the map never shows which data is
down to one copy, who sends what to whom, or where the rebuilt copies go.

This item draws a small, honest chunk layout inside the six node blocks:

- **30 chunks, 60 copies.** Two chunks for each of the 15 pairs of
  nodes, so every node holds exactly 10 copies and every
  pair of nodes shares exactly 2 chunks. Each node gets a 12-slot shelf
  with 10 slots filled.
- **Failure (68 %).** `node-6`'s 10 copies turn hatched. Their 10 partner
  copies, two on each survivor, get an amber ring: "only copy". The count
  is derived from the trace, `round(30 × (100 − protectedPercent) / 100)`
  = 10, so the glyphs and the counter cannot disagree.
- **Rebuild (89 %).** The undirected mesh becomes a directed one: survivor
  x sends its two single-copy chunks to x+1 and x+2 (mod 5, a regular
  tournament on five nodes). That uses each of the 10 survivor pairs
  exactly once, and every survivor sends 2 and receives 2. At 89 %,
  `round(30 × 0.11)` = 3 chunks are still single, so 7 arrows are drawn
  solid and 3 dashed (in flight), and every survivor has finished at
  least one. That is the many-to-many claim as a picture.
- **Rebalanced (100 %).** Every survivor's shelf shows 12 filled slots.
  A thin bar under the shelves reads "free before the failure: 2 of 12
  slots (1/6)". With five nodes absorbing one node's copies, each needed
  1/(N − 1) of its used space free; the pool was 83.3 % full and could
  not have healed above that.

## Motivation

- The twin's hero field, `rebuildParticipants == nodesOnline`, is a
  count. The shelves show what it means: five nodes each holding work of
  the same size at the same time.
- The 68 % on the counter becomes something a reader can point at:
  one third of the chunks had a copy on the dead node.
- The full shelves at the end teach spare capacity without a new engine
  concept: the pool needs room for the dead node's copies, spread
  evenly. That is the honest cost of the design, and the map currently
  hides it.
- It is not DCI-114 (erasure coding, a protection table) and not
  `TWIN_IMPROVEMENTS.md`'s PowerFlex ideas (a scale slider and fault-set
  bands); those change N or the placement rule, this draws today's six
  nodes.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerFlex/frontend/src/components/ClusterView.tsx`: draws regions
  by kind, client-to-node lines for live nodes, and when `rebuilding` is
  true an undirected quadratic arc for every pair of live nodes. Props
  include `active`, `rebuilding` and an `overlay` slot drawn inside the
  margin.
- `DellPowerFlex/backend/app/engine.py`: `ALL_NODES` (node-1 to node-6),
  `FAILED_NODE = "node-6"`, and per step `nodes_online`,
  `rebuild_participants` and `protected_percent` (0, 0, 100, 100, 100,
  68, 89, 100, 100).
- `DellPowerFlex/backend/app/models.py`: `ClusterState` has no chunk or
  placement field. Nothing in the frontend reads `protectedPercent`
  except the counters.
- `main` (`651374e`) has no PowerFlex twin.

## Proposed design

### Layout module (frontend only, pure)

`DellPowerFlex/frontend/src/chunkShelf.ts`:

- `CHUNKS`: 30 entries `{ id, nodes: [a, b] }`, two per unordered pair of
  `node-1` … `node-6`, ordered by pair then index. Built in code, not
  typed out.
- `singleCount(protectedPercent)`: `Math.round(30 * (100 - p) / 100)`.
- `rebuildMoves(survivors)`: for survivor i (0-based, sorted), its two
  chunks that were shared with the failed node go to survivors
  (i + 1) mod 5 and (i + 2) mod 5. Returns 10 `{ chunk, from, to }`.
- `shelfFor(step)`: per node, an array of 12 slot states:
  `empty | copy | lost | only | incoming | rebuilt`, derived from the
  phase, `active` and `singleCount`. Moves finish in round-robin order
  over senders (first move of each sender, then the second), so the
  first 7 finished moves at 89 % include every sender.

### Drawing (in `ClusterView`, through the existing `overlay` slot)

- Shelf: a 6 × 2 grid of small squares along the bottom third of each
  node block, scaled from the block's own `w` and `h` so a bigger anatomy
  still fits. Filled copies in the node kind's stroke colour; lost copies
  hatched (a local SVG pattern; reuse a shared one from `@twinsim/twin-ui`
  if it has one); "only" copies with an amber ring (the palette's warning tone).
- Directed mesh: the existing arcs keep their geometry; each gains a
  small arrowhead at its destination and a bead at mid-arc. Finished
  moves are solid, the rest dashed. The arc between two survivors is the
  one move between them, so no new arcs are added.
- Spare bar: under the node band, a two-colour bar of 12 cells per node
  width with the "1/6 free" caption, shown from the `pool` phase on.
- Text stays in `--text` and `--muted` tokens; nothing new in the legend
  except one chip, "only copy".

### Accessibility

`useAccessibleMap`'s description for each node gains "holds N copies,
M of them the only copy" from `shelfFor`, so the screen-reader story
matches the picture.

## Implementation steps

1. Write `chunkShelf.ts` with Vitest cases: 30 chunks, 10 copies per
   node, 2 chunks per pair; `singleCount(68) === 10`,
   `singleCount(89) === 3`, `singleCount(100) === 0`; the 10 moves use
   each survivor pair once, out-degree and in-degree 2 everywhere;
   after the moves every survivor holds 12 copies.
2. Add the shelf and spare bar through `overlay` in `App.tsx`, passing
   the current state's `protectedPercent`, `phase` and the `active` set.
3. Add arrowheads, beads and the solid/dashed split to the rebuild arcs.
4. Extend the accessible region descriptions; run the twin's Vitest,
   `npm run build` and the smoke test.

## Acceptance criteria

- At every step the number of "only copy" rings equals
  `round(30 × (100 − protectedPercent) / 100)`.
- During `rebuild`, exactly 10 arrows are drawn, one per survivor pair,
  each node with two outgoing and two incoming; 7 are solid.
- At `rebalanced` and `steady`, each survivor shows 12 of 12 slots
  filled and no ring or hatch remains.
- No backend file, golden trace or existing test changes.
- The map still renders without the overlay (tour mode with a camera)
  exactly as today.

## Effort estimate

M, about 4 to 5 hours: one pure layout module with tests (2 h), the
overlay drawing and arc changes (1.5 to 2 h), accessibility text and a
check across the reading levels (1 h). No engine work.

## Risks

- The 30-chunk layout is a teaching model, not PowerFlex's placement
  algorithm (real pools spread far more chunks with a randomised,
  balanced placement). The legend chip's tooltip says so.
- The 68 % in the engine differs from the exact 66.7 % of this layout;
  rounding makes both give 10 single chunks, and the test pins that so a
  future edit to either cannot drift silently.
- Small node blocks in the tour's zoomed-out camera may make the squares
  unreadable; hide the shelf below a minimum block width.

## Status history

- 2026-12-15: Proposed (catalog run, 04:00 ET slot). Arithmetic checked
  with a scratch script (30 chunks, 10 per node, regular tournament on
  five survivors, 12 per survivor after the rebuild). Files read on
  `add-ai-factory-twins` (`5f368ec`): `ClusterView.tsx`, `engine.py`,
  `models.py`.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
