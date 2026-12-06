// DCI-014: how many times each A and B element has crossed from memory so far.
//
// A tile fetch is one (tileRow, tileCol, kTile) operand pair: the A block
// rows(tileRow) x k(kTile) and the B block k(kTile) x cols(tileCol). The
// engine emits each pair once, in one of two shapes:
//   serial (spec_04): a LOAD state carrying the pair, then its compute states;
//   double buffered (spec_05): the first pair as a prologue LOAD, every later
//     pair streamed in behind the previous pair's compute. Its LOAD has no
//     state of its own, so it is counted when its first compute state starts,
//     which is when the data has to be in fast memory.
// One rule covers both: count a pair whenever a load or compute state carries
// a pair different from the last one counted. Consecutive pairs always differ,
// so each is counted exactly once, and the totals at `done` do not depend on
// double buffering (it changes when a tile arrives, not how often).
//
// Pure: no React, so tests/fetchCounts.test.mjs can run it under node.

export interface FetchState {
  phase: string;
  tileRow: number | null;
  tileCol: number | null;
  kTile: number | null;
}

export interface FetchCounts {
  a: number[][]; // M x K
  b: number[][]; // K x N
  max: number; // largest count in either panel (0 before the first load)
}

function span(index: number, t: number, axis: number): [number, number] {
  const start = index * t;
  return [start, Math.min(start + t, axis)];
}

/** Indices (into `trace`) of the states at which a tile pair is fetched. */
export function fetchEvents(trace: FetchState[]): number[] {
  const out: number[] = [];
  let last = "";
  for (let idx = 0; idx < trace.length; idx++) {
    const s = trace[idx];
    if (s.phase !== "load" && s.phase !== "compute") continue;
    if (s.tileRow === null || s.tileCol === null || s.kTile === null) continue;
    const key = `${s.tileRow},${s.tileCol},${s.kTile}`;
    if (key !== last) {
      out.push(idx);
      last = key;
    }
  }
  return out;
}

/** Per-element fetch counts at `cursor` (inclusive) for an M x K x N matmul
 * tiled at `tileSize` (already resolved: 1 <= t <= max(M, K, N)). */
export function fetchCounts(
  trace: FetchState[],
  cursor: number,
  mRows: number,
  kDepth: number,
  nCols: number,
  tileSize: number,
  events: number[] = fetchEvents(trace),
): FetchCounts {
  const a = Array.from({ length: mRows }, () => Array(kDepth).fill(0));
  const b = Array.from({ length: kDepth }, () => Array(nCols).fill(0));
  let max = 0;
  for (const idx of events) {
    if (idx > cursor) break;
    const s = trace[idx];
    const [r0, r1] = span(s.tileRow as number, tileSize, mRows);
    const [c0, c1] = span(s.tileCol as number, tileSize, nCols);
    const [k0, k1] = span(s.kTile as number, tileSize, kDepth);
    for (let i = r0; i < r1; i++)
      for (let k = k0; k < k1; k++) max = Math.max(max, ++a[i][k]);
    for (let k = k0; k < k1; k++)
      for (let j = c0; j < c1; j++) max = Math.max(max, ++b[k][j]);
  }
  return { a, b, max };
}

/** What a finished run fetches per element: each A element once per column
 * tile of C, each B element once per row tile. With one tile both are 1; with
 * no reuse at all (one element per tile) A is N and B is M. */
export function expectedFetches(
  mRows: number,
  nCols: number,
  tileSize: number,
): { a: number; b: number; aNoReuse: number; bNoReuse: number } {
  return {
    a: Math.ceil(nCols / tileSize),
    b: Math.ceil(mRows / tileSize),
    aNoReuse: nCols,
    bNoReuse: mRows,
  };
}
