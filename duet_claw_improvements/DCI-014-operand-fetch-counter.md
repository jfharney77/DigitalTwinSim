# DCI-014 Operand fetch counter on the A and B panels

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

Shade every cell of the A and B matrix panels by how many times that element
has been loaded from memory so far, so the learner sees tiling's payoff
directly: with one tile per matrix each element crosses once, and with smaller
tiles each crosses once per tile it serves. A small legend states the count
for the current tile size and the count with no reuse at all.

## Motivation

The GPU visualizer teaches that tiling exists to reuse data, and spec_04
reports the consequence as one number, arithmetic intensity, in the roofline
read-out. Nothing on screen shows *which* data was reused or how often each
element was fetched. The C panel already shows per-cell accumulation depth by
replaying the trace; the A and B panels only show values and tile overlays.
A fetch count on A and B is the missing half of the picture, and it makes
"smaller tiles, more traffic" visible as darker panels.

## Current state

- `GPU/frontend/src/components/MatrixPanels.tsx` (201 lines, on
  `add-ai-factory-twins`): `cellDepths()` replays the trace up to the cursor
  to compute each C cell's depth; `tileSpan()` maps a tile index to a row or
  column span; `Grid` draws one panel.
- `frontend/src/components/MatrixPanels.tsx` on `main`: the older copy of the
  same component.
- `GPU/backend/app/models.py`: `SimState.tile_row`, `tile_col`, `k_tile`
  (spec_03); LOAD states are single steps with `stalled` and `cycle_cost`
  (spec_04); `double_buffer` adds background prefetch (spec_05), where loads
  overlap compute and carry `prefetching`.
- No existing spec or `spec_19`/`20`/`21` small win counts fetches per element.

## Proposed design

- **New pure helper** `fetchCounts(trace, cursor, M, K, N, tileSize)` in
  `MatrixPanels.tsx`, beside `cellDepths()`. For each state up to the cursor
  that loads operands (a LOAD-phase state, or a compute state flagged as
  prefetching under double buffering), increment every A cell in
  `tileSpan(tile_row) × tileSpan(k_tile)` and every B cell in
  `tileSpan(k_tile) × tileSpan(tile_col)`.
- **Shading:** a sequential tint of the panel's existing cell color, from
  0 fetches (no tint) to the run's maximum; the number appears on hover with
  the formula's existing tooltip.
- **Legend line** under the panels: "Each A element is fetched N/T times at
  tile size T (once with one tile, N times with no reuse)", computed from the
  profile and workload, not hard-coded.
- **Engine-side check (backend test, no wire change):** the sum over all
  elements of fetches × element bytes equals the bytes spec_04 charges for
  LOAD states. If the engine's byte accounting is not exposed per state,
  assert it in `test_bandwidth.py` from the same replay logic written in
  Python.

## Implementation steps

1. Confirm from `engine.py` exactly which states represent operand loads under
   single and double buffering, and whether prefetch is its own state.
2. Write `fetchCounts()` with a unit test in the frontend package (or as a
   Python mirror in the backend tests if the frontend has no test runner yet).
3. Draw the tint and hover counts in `Grid` for A and B only.
4. Add the legend line.
5. Port to `main`'s `MatrixPanels.tsx` if `main` is still deployed.

## Acceptance criteria

- With `tile_size = 0` (one tile), every A and B cell reads 1 at `done`.
- With `tile_size = T` dividing N, every A cell reads N/T at `done`, every B
  cell reads N/T at `done`.
- Ragged tiles (T not dividing N) give the counts the replay predicts and the
  backend byte check passes.
- Counts never decrease as the cursor moves forward and reset when N changes.
- With double buffering on, counts at `done` equal those with it off (overlap
  changes when, not how often).

## Effort estimate

M (2 to 6 hours). One helper mirroring an existing one, a tint in an existing
grid, a legend line and a backend cross-check. The only real investigation is
step 1.

## Risks

- `GPU/frontend/src/` is in the in-flight Visual set's no-touch zone; sequence
  after it lands.
- With M×K×N rectangular shapes (spec_22), A is M×K and B is K×N; the helper
  must take the three dimensions, not assume square.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/frontend/src/fetchCounts.ts`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built.
