# DCI-390 Hold the GPU twin's C panel to the engine's MAC count: move `cellDepths` out of `MatrixPanels` into a tested module and check, on real engine traces (serial, double-buffered, tensor path, rectangular, ragged tiles), that the sum of per-cell depths equals `macDone` at every cursor, so a future schedule that reorders k (such as Stream-K) cannot quietly make the C grid lie

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** S
- **Added:** 2026-12-17

## Summary

`MatrixPanels` decides how far each C cell has accumulated by replaying
the trace in the browser: on a compute state every cell of the active
tile is set to `min(state.k, K)`, on writeback to `K`. The engine counts
the same work as `macDone`, adding `tile cells × ranks` on each compute
state. The two are computed independently, in two languages, and
nothing checks that they agree.

They agree today, for a reason that is easy to break: the engine walks
each C tile's k-tiles in order from 0, so a tile's depth after a step is
exactly the global `k`. A schedule that splits K across workers
(Stream-K, which `waves.py` already analyses as an alternative but
does not put in the trace), or that visits
k-tiles out of order, would set a cell to `k` while the cell had only
summed part of `[0, k)`, and the C grid would show finished sums that do
not exist.

The contract: for every cursor `c`,

    Σ_{i,j} depth_c[i][j] == trace[c].macDone

(writeback sets cells to `K`, which they already are when the tile's
last k-tile has run, so the identity holds there too).

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `GPU/frontend/src/components/MatrixPanels.tsx`: `cellDepths(trace,
  cursor, mRows, nCols, kDepth, tileSize)`, private to the component.
- `GPU/frontend/tests/fetchCounts.test.mjs`: the pattern to copy; it
  transpiles a `.ts` module with the installed TypeScript and runs under
  `node --test`, but builds its traces by hand, without `ranksPerStep`.
- `GPU/backend/app/engine.py`: `_simulate` and `_simulate_pipelined`,
  both adding `len(cells) * ranks` to `mac_done` per compute state.
- No fixture traces from the engine are checked into the frontend tests.

## Proposed design

1. Move `cellDepths` (unchanged) to `GPU/frontend/src/cellDepths.ts`,
   exported; `MatrixPanels` imports it.
2. `GPU/backend/scripts/dump_fixture_traces.py`: runs `simulate` on a
   fixed list of workloads and writes
   `GPU/frontend/tests/fixtures/traces.json` (trace states reduced to
   `phase`, `k`, `macDone`, `tileRow`, `tileCol`, `kTile`,
   `ranksPerStep`, plus M, K, N, tile size). Workloads: N = 8 whole
   matrix; N = 8 tile 4; N = 10 tile 4 (ragged edges); M = 8, K = 16,
   N = 4 tile 4; N = 16 tile 8 double-buffered; N = 32 tensor path on
   the default profile. About 40 KB.
3. `GPU/frontend/tests/cellDepths.test.mjs`: for each fixture and every
   cursor, the depth sum equals `macDone`; at the last state every depth
   equals K.
4. A backend test that regenerates the fixture in memory and compares it
   with the checked-in file, so an engine change that alters the traces
   fails until the fixture is refreshed (and the frontend test re-run).

## Implementation steps

1. Move the function; build the frontend to confirm nothing else
   changed.
2. Write the dump script and the fixture.
3. Write the node test and the backend freshness test; run both.
4. Note in `GPU/CLAUDE.md` under invariants: "the C grid's replay equals
   `macDone` at every cursor".

## Acceptance criteria

- Both tests pass on the current engine.
- Changing one compute state's `k` in a fixture by hand makes the node
  test fail with the cursor and the two sums in the message.
- No change to any rendered output.

## Effort estimate

S (under 2 hours): one function moved, one small script, two short
tests.

## Risks

- If DCI-388 (numerics) lands, its replay should use the same visiting
  order; a shared fixture makes that cheap to check too.
- The fixture can go stale; the backend freshness test is what keeps it
  honest.

## Status history

- 2026-12-17: Proposed (catalog run, 04:00 ET slot, started from the
  channel). `cellDepths`, both engine paths and the existing node test
  read on `5f368ec`; the identity checked by reading the code, not run.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
