import type { SimState } from "./types";

// DCI-390: how far each C cell has accumulated at the cursor, replayed from
// the trace. Moved out of MatrixPanels unchanged so it can be tested against
// real engine traces: the sum of these depths equals the engine's macDone at
// every cursor (tests/cellDepths.test.mjs, on tests/fixtures/traces.json).
//
// The replay sets a tile's cells to the state's global k. That is right only
// while the engine walks each tile's k-tiles in order from 0, as both of its
// schedules do. A schedule that visits k out of order would have to carry a
// per-tile count on the wire; the test is what would say so.

type DepthState = Pick<SimState, "phase" | "k" | "tileRow" | "tileCol">;

export function tileSpan(index: number, tileSize: number, axis: number): [number, number] {
  const start = index * tileSize;
  return [start, Math.min(start + tileSize, axis)];
}

// Per-cell accumulation depth (0..K) at the current cursor, over the M×N output.
export function cellDepths(
  trace: DepthState[],
  cursor: number,
  mRows: number,
  nCols: number,
  kDepth: number,
  tileSize: number,
): number[][] {
  const depth: number[][] = Array.from({ length: mRows }, () =>
    Array(nCols).fill(0),
  );
  for (let idx = 0; idx <= cursor && idx < trace.length; idx++) {
    const s = trace[idx];
    if (s.tileRow === null || s.tileCol === null) continue;
    const [r0, r1] = tileSpan(s.tileRow, tileSize, mRows);
    const [c0, c1] = tileSpan(s.tileCol, tileSize, nCols);
    if (s.phase === "compute") {
      for (let i = r0; i < r1; i++)
        for (let j = c0; j < c1; j++) depth[i][j] = Math.min(s.k, kDepth);
    } else if (s.phase === "writeback") {
      for (let i = r0; i < r1; i++)
        for (let j = c0; j < c1; j++) depth[i][j] = kDepth;
    }
  }
  return depth;
}
