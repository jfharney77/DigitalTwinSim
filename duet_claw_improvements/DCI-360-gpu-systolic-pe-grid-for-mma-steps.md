# DCI-360 Open the tensor-core flash into a grid in the GPU twin: on each MMA step an R x C grid of multiply-accumulate cells where A's values march right and B's march down one cell a beat, so a 16 x 16 x 16 step takes 46 beats with the grid busy 34.8 % of them, and a double-buffered tile that streams four steps without refilling reaches 68.1 % (illustrative)

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

`GPU/spec_23_tensor_core_mode.md` added tensor-core execution to the GPU
twin: on an MMA step the engine paints every lane of the owning SM `"mma"`,
and `DieView` flashes the whole SM in one colour with a `×mma_k` badge.
Spec_23 left one thing out on purpose: "No systolic *data-marching*
animation (PE-grid choreography is its own spec if ever)". This is that
spec. The original roadmap item in `initial_spec.md` §7 asks for exactly
this ("systolic-array animation (data marching through a PE grid)").

When the cursor is on an MMA step, a panel beside `DieView` shows the step
as an output-stationary grid of R x C cells (R = rows of the C tile the
step works on, C = its columns, each at most `mma_m` x `mma_n`). Row i of A
enters from the left delayed i beats, column j of B enters from the top
delayed j beats, and each cell multiplies what meets in it and adds into
its own C value. The grid's beats are sub-ticks played by the app's clock
inside the step's dwell; the engine is not touched.

The arithmetic the picture makes visible: a K-deep product on an R x C
grid ends when the last pair reaches the far corner, after K + R + C − 2
beats, while useful work is K beats per cell.

| Case | R x C | K per step | Beats | Grid busy |
|---|---|---|---|---|
| N = 8, no tiling | 8 x 8 | 8 | 22 | 36.4 % |
| N = 16, no tiling | 16 x 16 | 16 | 46 | 34.8 % |
| N = 64, tile 16, serial (spec_03) | 16 x 16 | 16, refilled 4 times | 4 x 46 | 34.8 % |
| N = 64, tile 16, double-buffered (spec_05) | 16 x 16 | 64 streamed | 94 | 68.1 % |
| N = 64, tile 8, double-buffered | 8 x 8 | 64 streamed (8 steps of 8) | 78 | 82.1 % |

So the panel retells spec_05's lesson inside the tensor core: when the next
k-chunk is already loaded, the grid keeps its C values and the new A and B
values follow the old ones in without the grid emptying; when it is not,
the grid drains and refills, and two thirds of its beats are fill and drain.

## Motivation

- An SM tile flashing one colour shows that the tensor core did a lot at
  once; it does not show why a small tile wastes it. The fill-and-drain
  triangle does, and it is the same picture for every matrix engine.
- The roadmap asked for it, and spec_22 noted that a systolic array "is
  natively M×K×N", so rectangular workloads already give it non-square
  grids to draw.
- No catalog item covers it (DCI-005, DCI-044 and DCI-045 touch tensor
  mode only as a throughput multiplier).

## Current state

- `GPU/backend/app/models.py` (`add-ai-factory-twins` `5f368ec`):
  `TensorSpec.mma_m/mma_n/mma_k = 16`; `SimState.mma: bool`,
  `SimState.ranks_per_step`; `CoreState` includes `"mma"`;
  `Workload.execution = "cuda" | "tensor"`, `Workload.double_buffer`,
  `tile_size`, rectangular `M`/`K`.
- `GPU/backend/app/engine.py`: tensor mode consumes
  `min(mma_k, k1 - kk)` ranks per state; `tile_row/tile_col/k_tile` on each
  state.
- `GPU/frontend/src/components/DieView.tsx` paints SMs; `Counters.tsx`
  shows ranks per step; `MatrixPanels.tsx` already replays the trace to
  find each C cell's accumulation depth.
- Spec_23 §7 excludes this animation.

## Proposed design

- `GPU/frontend/src/systolic.ts` (pure):
  - `gridFor(state, profile, workload)`: R, C and K for the step, from the
    tile bounds and `ranksPerStep`; null off MMA steps.
  - `beats(R, C, K) = K + R + C − 2`; `busy(R, C, K) = K / beats`.
  - `streamed(trace, cursor)`: true when this MMA step follows another on
    the same output tile with no load step between them (double-buffered),
    so the grid continues instead of refilling; the beat counter then runs
    across the tile's steps.
  - `cellAt(i, j, beat)`: which k (if any) cell (i, j) works on at that
    beat: `k = beat − i − j` when 0 ≤ k < K.
- `GPU/frontend/src/components/SystolicPanel.tsx`: the grid as SVG, A
  values entering on the left edge and B values on the top edge (from the
  operands `MatrixPanels` already holds), cells shaded by how many k they
  have accumulated, a beat counter and a "grid busy" figure. A
  diagonal wavefront is what the reader should see.
- `App.tsx` passes a sub-step fraction of the current dwell (it owns the
  clock); the panel maps it to a beat. Paused, a scrub control steps beats.
- InfoDot text: "A generic matrix engine drawn as a systolic array. Real
  tensor cores are not documented to work this way; matrix engines such
  as Google's TPU are. The beat count is illustrative."

## Implementation steps

1. Write `systolic.ts` with Vitest cases pinned to the table (22 / 46 / 94
   / 78 beats; 36.4 / 34.8 / 68.1 / 82.1 % busy), `cellAt` at the corners,
   and `streamed` true only on double-buffered traces.
2. Build `SystolicPanel.tsx`; show it only when `state.mma` is true, so
   scalar-mode traces render exactly as today.
3. Wire the dwell fraction from `App.tsx`; no change to `setInterval` or
   to the engine.
4. Add a lesson-tour step (spec_18) on the first MMA step of the
   N = 64, tile 16 run, serial then double-buffered.
5. Add a smoke check: on a tensor run the panel has R x C cells.

## Acceptance criteria

- Scalar traces and their screenshots are unchanged.
- On an N = 16 tensor run the panel shows 256 cells, ends at beat 46 and
  reports 34.8 % busy.
- On N = 64, tile 16 the busy figure is 34.8 % serial and 68.1 %
  double-buffered, computed by `systolic.ts`, not typed.
- Cell (R − 1, C − 1) is the last to finish, at beat K + R + C − 3
  (counting from 0).
- Engine purity and all backend tests unchanged.

## Effort estimate

M (about 5 to 6 hours): a pure helper with tests, one SVG panel with a
sub-step animation, and a tour step. The engine is untouched.

## Risks

- NVIDIA does not document its tensor cores as systolic arrays. The panel
  must present a generic matrix engine, per the house rule that "SM",
  "core" and "warp" are generic vocabulary.
- A 16 x 16 grid is 256 animated cells; render cell shading through one
  path per row or a canvas fallback if frame rate drops.
- Sub-step animation must stay a view of the step, never new trace
  states, or the "Step advances exactly one state" invariant breaks.

## Status history

- 2026-12-16: Proposed (catalog run, 04:00 ET slot, started from the
  channel). Beat counts from the formula above; field names read from the
  GPU twin at `add-ai-factory-twins` `5f368ec`.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
