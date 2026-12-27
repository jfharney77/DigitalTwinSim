# DCI-386 Draw the slice each step consumes on the GPU twin's MatrixPanels: on a compute step, the A columns and B rows in `[k − r, k)` inside the active tiles get a bracket and a "k" tag, and the active C tile shows "+= rank-r" with the step's MAC count, so a 1-rank CUDA step reads as one outer product and a 16-rank tensor step as sixteen at once

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

`MatrixPanels` (the A, B and C grids of the GPU twin) shows *which tiles*
are in fast memory: on every load or compute step, the whole active A
tile, B tile and C tile are painted `op-loading` or `op-active`. It never
shows *what the step does inside them*. Every compute step adds one rank
(the CUDA path) or `ranksPerStep` ranks (the tensor path, spec_23) to the
active C tile: the outer product of A's columns `[k − r, k)` with B's
rows `[k − r, k)`, where `k` is the state's global accumulation depth
and `r` is `ranksPerStep ?? 1`. The trace already carries both numbers.

This item draws that slice:

- **A:** the `r` active columns inside the active A tile get a 2 px
  vertical bracket and a small `k` tag above the grid (`k 5` for one
  rank, `k 33–48` for sixteen).
- **B:** the matching `r` rows inside the active B tile get a horizontal
  bracket and the same tag at the left.
- **C:** the active C tile keeps `c-active` and gains a corner label
  `+= rank-1` or `+= rank-16`, with the step's MAC count
  (`tile cells × r`, which is exactly the engine's `macDone` increment)
  in the tile's title text.

On load, writeback, idle and done steps nothing is drawn, as now.

## Motivation

The twin's lesson about tiling (spec_03) and its lesson about tensor
cores (spec_23) both rest on the same picture: matrix multiply is a sum
of outer products, and hardware chooses how many it takes in one bite.
The panels currently show a whole tile glowing for 16 steps in a row on
the CUDA path and 1 step on the tensor path, which is true but does not
show why one path needs 16 times fewer steps. The bracket moving one
column at a time, against a bracket 16 columns wide that jumps, shows it
without a word of text.

It is distinct from DCI-014 (fetch counts tint each operand cell by how
often it crossed from memory, a running total) and from DCI-360 (a
separate R × C grid that opens one tensor-core MMA into multiply-accumulate
cells). This item works on the existing three grids and uses only the
state at the cursor.

## Current state (`add-ai-factory-twins` at `5f368ec`; `main` at `651374e` has an older copy)

- `GPU/frontend/src/components/MatrixPanels.tsx`: `cellDepths` replays
  the trace to the cursor; `inActiveA`, `inActiveB`, `inActiveC` test the
  active tiles from `tileRow`, `tileCol` and `kTile`; `opClass` is
  `op-loading` on load and `op-active` otherwise. `Grid` adds `tile-top`
  and `tile-left` edges and the DCI-014 `fetched` tint.
- `GPU/backend/app/engine.py`: compute states carry `k` as the global
  depth after the step (`kk += ranks`), `ranks_per_step` (wire name
  `ranksPerStep`, `null` on the CUDA path), `tile_row`, `tile_col` and
  `k_tile`, in both `simulate` paths (serial and `_simulate_pipelined`).
- `GPU/frontend/src/styles.css`: `.cell.op-active`, `.cell.op-loading`,
  `.cell.c-active`.

## Proposed design

A pure helper, `GPU/frontend/src/rankSlice.ts`:

```ts
export interface RankSlice {
  k0: number; // first consumed index, inclusive
  k1: number; // last consumed index, exclusive (== state.k)
  rows: [number, number]; // active A/C rows
  cols: [number, number]; // active B/C cols
  macs: number; // (rows span) × (cols span) × (k1 − k0)
}
export function rankSlice(s: SimState, t: number, m: number, n: number): RankSlice | null;
```

It returns `null` unless `s.phase === "compute"` and the tile fields are
set; `k1 = s.k`, `k0 = s.k − (s.ranksPerStep ?? 1)`, tile spans clipped
to `m` and `n` as `tileSpan` already does.

`Grid` takes an optional `marks(i, j)` returning a short class list
(`slice-col`, `slice-row`, `slice-first`, `slice-last`) and an optional
`tag` string drawn above (A) or beside (B) the grid. CSS draws the
bracket with an inset `box-shadow` on the first and last marked cell of
each line, so no SVG overlay is needed and the grid stays a CSS grid.

Colours: the bracket uses the existing compute amber at full opacity
over the `op-active` fill, so it reads as "the part of the active tile
being used now"; nothing new is added to the legend except one line,
"Bracket: the columns of A and rows of B this step multiplies".

## Implementation steps

1. Write `rankSlice.ts` and `tests/rankSlice.test.mjs` (node --test with
   the TypeScript transpile used by `fetchCounts.test.mjs`): a 4 × 4
   whole-matrix CUDA trace gives slices k0 = 0..3 one wide; a 16 × 16
   tensor trace with `ranksPerStep` 16 gives one slice 0..16; an 8 × 8
   trace at tile 4 gives slices inside the right tile spans; load and
   writeback give `null`.
2. Add `marks` and `tag` to `Grid`, wire them from `MatrixPanels`, add
   the CSS.
3. Add the C corner label and title text, and one legend line.
4. Check by hand at N = 8 tile 4 CUDA, N = 32 tensor, rectangular
   M = 8 K = 16 N = 4, and double-buffered, that the bracket never
   leaves the active tile.

## Acceptance criteria

- On every compute state, `rankSlice(...).macs` equals
  `macDone − previous macDone` (checked in the test over whole traces).
- No marks on load, writeback, idle or done states.
- The bracket width equals `ranksPerStep` on the tensor path and 1 on
  the CUDA path.
- Existing `op-active`, `c-active` and `fetched` styling is unchanged
  where no slice is drawn.

## Effort estimate

M (2 to 6 hours): one small pure helper with tests, a prop on `Grid`,
some CSS and a legend line. No backend change.

## Risks

- At N = 64 the cells are small; the bracket must stay visible at the
  compact size. Fall back to tinting the marked cells if the shadow is
  lost.
- If DCI-360 lands, its MMA grid and this bracket should share the
  `rankSlice` helper so the two views cannot disagree.

## Status history

- 2026-12-17: Proposed (catalog run, 04:00 ET slot, started from the
  channel). Field names and step semantics read from `engine.py`,
  `types.ts` and `MatrixPanels.tsx` on `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
