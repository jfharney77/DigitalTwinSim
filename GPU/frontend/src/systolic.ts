import type { SimState } from "./types";
import { rankSlice } from "./rankSlice";

// DCI-360: one tensor-core MMA step drawn as an output-stationary systolic
// grid of R × C multiply-accumulate cells. Row i of A enters from the left
// one beat later than row i - 1, column j of B enters from the top one beat
// later than column j - 1, and every value moves one cell a beat. So the pair
// for rank k meets in cell (i, j) on beat k + i + j, and a K-deep product
// ends when the last pair reaches the far corner.
//
// This is a generic matrix engine. Real tensor cores are not documented to
// work this way, and every beat count here is illustrative. The beats are
// sub-ticks of one trace state, played by the app's clock: nothing here adds
// a state to the trace. Pure.

type GridState = Pick<
  SimState,
  "phase" | "k" | "tileRow" | "tileCol" | "kTile" | "ranksPerStep" | "mma" | "opIndex"
>;

export interface PeGrid {
  rows: number; // R: grid rows drawn (at most mmaM)
  cols: number; // C: grid columns drawn (at most mmaN)
  r0: number; // row of C (and A) that grid row 0 works on
  c0: number; // column of C (and B) that grid column 0 works on
  tileRows: number; // the C tile the step works on
  tileCols: number;
  grids: number; // how many mmaM × mmaN grids the tile takes (this is the first)
  k0: number; // ranks this step consumes, [k0, k1)
  k1: number;
}

/** The grid for an MMA step, or null on any other state. `t` is the effective
 *  tile size and `m` × `n` the shape of C, as rankSlice takes them. */
export function gridFor(
  s: GridState | null | undefined,
  t: number,
  m: number,
  n: number,
  mmaM: number,
  mmaN: number,
): PeGrid | null {
  if (!s || !s.mma) return null;
  const sl = rankSlice(s, t, m, n);
  if (!sl || mmaM < 1 || mmaN < 1) return null;
  const tileRows = sl.rows[1] - sl.rows[0];
  const tileCols = sl.cols[1] - sl.cols[0];
  return {
    rows: Math.min(tileRows, mmaM),
    cols: Math.min(tileCols, mmaN),
    r0: sl.rows[0],
    c0: sl.cols[0],
    tileRows,
    tileCols,
    grids: Math.ceil(tileRows / mmaM) * Math.ceil(tileCols / mmaN),
    k0: sl.k0,
    k1: sl.k1,
  };
}

/** Beats until the last pair has met in the far corner. */
export function beats(R: number, C: number, K: number): number {
  return K + R + C - 2;
}

/** Share of cell-beats spent multiplying: R·C·K of R·C·beats. */
export function busy(R: number, C: number, K: number): number {
  return K / beats(R, C, K);
}

/** Which rank cell (i, j) multiplies during `beat` (counted from 0), or null
 *  when the cell is waiting for its first pair or has passed its last. */
export function cellAt(i: number, j: number, beat: number, K: number): number | null {
  const k = beat - i - j;
  return k >= 0 && k < K ? k : null;
}

/** Ranks cell (i, j) has added after `elapsed` beats. */
export function accumulated(i: number, j: number, elapsed: number, K: number): number {
  return Math.max(0, Math.min(K, elapsed - i - j));
}

function sameGrid(a: GridState, b: GridState): boolean {
  return (
    a.mma &&
    b.mma &&
    a.phase === "compute" &&
    b.phase === "compute" &&
    a.tileRow === b.tileRow &&
    a.tileCol === b.tileCol &&
    (a.opIndex ?? null) === (b.opIndex ?? null)
  );
}

/** True when this MMA step follows another on the same output tile with no
 *  other state between them: the next ranks are already resident, so the grid
 *  keeps its sums and the new values follow the old ones in. */
export function streamed(trace: GridState[], cursor: number): boolean {
  const s = trace[cursor];
  const prev = trace[cursor - 1];
  return !!s && !!prev && sameGrid(prev, s) && prev.k === s.k - (s.ranksPerStep ?? 1);
}

export interface PeRun {
  first: number; // cursor of the run's first step
  last: number; // cursor of its last step
  steps: number;
  k0: number; // ranks the whole run consumes, [k0, k1)
  k1: number;
}

/** The unbroken run of MMA steps on one output tile that contains `cursor`,
 *  or null when the cursor is not on an MMA step. A serial trace breaks the
 *  run at every load; a double-buffered one runs through the tile. */
export function runAt(trace: GridState[], cursor: number): PeRun | null {
  const s = trace[cursor];
  if (!s || !s.mma || s.phase !== "compute") return null;
  let first = cursor;
  while (streamed(trace, first)) first--;
  let last = cursor;
  while (last + 1 < trace.length && streamed(trace, last + 1)) last++;
  return {
    first,
    last,
    steps: last - first + 1,
    k0: trace[first].k - (trace[first].ranksPerStep ?? 1),
    k1: trace[last].k,
  };
}

export interface BeatWindow {
  total: number; // beats in the whole run
  from: number; // elapsed beats when this step starts
  to: number; // elapsed beats when it ends (the last step also drains)
  K: number; // ranks in the whole run
  busy: number; // K / total
}

/** The beats that belong to the step at `cursor`. Rank k of the run enters on
 *  beat k, so a step owns the beats its own ranks enter on, and the run's
 *  last step also owns the R + C - 2 beats that drain the grid. */
export function beatWindow(
  trace: GridState[],
  cursor: number,
  R: number,
  C: number,
): BeatWindow | null {
  const run = runAt(trace, cursor);
  if (!run) return null;
  const s = trace[cursor];
  const K = run.k1 - run.k0;
  const total = beats(R, C, K);
  const from = s.k - (s.ranksPerStep ?? 1) - run.k0;
  return {
    total,
    from,
    to: cursor === run.last ? total : s.k - run.k0,
    K,
    busy: busy(R, C, K),
  };
}

/** Elapsed beats for a fraction 0..1 of the step's dwell. */
export function beatAt(w: BeatWindow, fraction: number): number {
  const f = Math.max(0, Math.min(1, fraction));
  return w.from + Math.round(f * (w.to - w.from));
}
