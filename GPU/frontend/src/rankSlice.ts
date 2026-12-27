import type { SimState } from "./types";

// DCI-386: the slice of A and B one compute step consumes. Matrix multiply is
// a sum of outer products; a scalar step adds one (rank k), a tensor step adds
// ranksPerStep of them at once. The state's k is the depth after the step, so
// the step consumed columns [k - r, k) of A and rows [k - r, k) of B, inside
// the active tiles. Pure, and built only from the state at the cursor.

type SliceState = Pick<
  SimState,
  "phase" | "k" | "tileRow" | "tileCol" | "kTile" | "ranksPerStep"
>;

export interface RankSlice {
  k0: number; // first consumed index, inclusive
  k1: number; // last consumed index, exclusive (== state.k)
  ranks: number; // k1 - k0
  rows: [number, number]; // active A/C rows, [start, end)
  cols: [number, number]; // active B/C cols, [start, end)
  macs: number; // (rows span) × (cols span) × ranks: the step's macDone increment
}

function span(index: number, tileSize: number, axis: number): [number, number] {
  const start = index * tileSize;
  return [start, Math.min(start + tileSize, axis)];
}

/** The slice state `s` consumes, or null when it is not a compute step.
 *  `t` is the effective tile size, `m` × `n` the shape of C. */
export function rankSlice(
  s: SliceState | null | undefined,
  t: number,
  m: number,
  n: number,
): RankSlice | null {
  if (!s || s.phase !== "compute") return null;
  if (s.tileRow == null || s.tileCol == null || s.kTile == null) return null;
  const ranks = s.ranksPerStep ?? 1;
  const k1 = s.k;
  const k0 = k1 - ranks;
  // The slice must lie inside the active k-tile; a state that says otherwise
  // is not one this picture can draw.
  if (ranks < 1 || k0 < s.kTile * t || k1 > s.kTile * t + t) return null;
  const rows = span(s.tileRow, t, m);
  const cols = span(s.tileCol, t, n);
  if (rows[1] <= rows[0] || cols[1] <= cols[0]) return null;
  return {
    k0,
    k1,
    ranks,
    rows,
    cols,
    macs: (rows[1] - rows[0]) * (cols[1] - cols[0]) * ranks,
  };
}

/** "k 5" for one rank, "k 33–48" for sixteen: counted from 1, so the last
 *  number is the k the counters show after the step. */
export function sliceTag(sl: RankSlice): string {
  return sl.ranks === 1 ? `k ${sl.k1}` : `k ${sl.k0 + 1}–${sl.k1}`;
}

/** Is A[i][j] in the slice? (rows of the active tile, columns k0..k1) */
export function inSliceA(sl: RankSlice, i: number, j: number): boolean {
  return i >= sl.rows[0] && i < sl.rows[1] && j >= sl.k0 && j < sl.k1;
}

/** Is B[i][j] in the slice? (rows k0..k1, columns of the active tile) */
export function inSliceB(sl: RankSlice, i: number, j: number): boolean {
  return i >= sl.k0 && i < sl.k1 && j >= sl.cols[0] && j < sl.cols[1];
}

/** Class list for one cell of a marked block [r0, r1) × [c0, c1): "slice"
 *  plus the edges of the block the cell sits on, which carry the bracket. */
export function sliceMarks(
  r: [number, number],
  c: [number, number],
  i: number,
  j: number,
): string {
  if (i < r[0] || i >= r[1] || j < c[0] || j >= c[1]) return "";
  return (
    "slice" +
    (i === r[0] ? " slice-n" : "") +
    (i === r[1] - 1 ? " slice-s" : "") +
    (j === c[0] ? " slice-w" : "") +
    (j === c[1] - 1 ? " slice-e" : "")
  );
}
