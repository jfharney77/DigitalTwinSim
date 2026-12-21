// DCI-388: reading the rounded replay (POST /api/numerics) at the cursor.
// The backend sends, per C cell, the accumulator after every compute step
// that touched it; the C grid already knows each cell's depth (cellDepths),
// so the value on screen is a lookup, not a second rounding implementation.
// tests/numerics.test.mjs checks the lookup against the backend's own
// per-state counts on tests/fixtures/numerics.json.

export interface Partials {
  chunkEnds: number[]; // depths a cell passes through, rising
  partials: number[][][]; // [i][j][c]: accumulator at depth chunkEnds[c]
}

// The accumulator of C[i][j] once `depth` ranks are in. 0 before any; null if
// the depth is not one the replay stopped at (a trace the replay was not
// made from), so the caller can fall back to the exact value.
export function roundedAt(p: Partials, i: number, j: number, depth: number): number | null {
  if (depth <= 0) return 0;
  const c = p.chunkEnds.indexOf(depth);
  const v = c < 0 ? undefined : p.partials[i]?.[j]?.[c];
  return v === undefined ? null : v;
}

export function exactAt(a: number[][], b: number[][], i: number, j: number, depth: number): number {
  let sum = 0;
  for (let k = 0; k < depth; k++) sum += a[i][k] * b[k][j];
  return sum;
}

// Cells whose accumulator differs from the exact partial sum at these depths.
export function wrongAt(p: Partials, a: number[][], b: number[][], depth: number[][]): number {
  let wrong = 0;
  for (let i = 0; i < depth.length; i++)
    for (let j = 0; j < depth[i].length; j++) {
      const r = roundedAt(p, i, j, depth[i][j]);
      if (r !== null && r !== exactAt(a, b, i, j, depth[i][j])) wrong++;
    }
  return wrong;
}

// One cell's running sum for the chart: a point per depth the replay stopped at.
export function cellPath(
  p: Partials,
  a: number[][],
  b: number[][],
  i: number,
  j: number,
): { k: number; exact: number; rounded: number }[] {
  const out = [{ k: 0, exact: 0, rounded: 0 }];
  p.chunkEnds.forEach((k, c) => {
    const rounded = p.partials[i]?.[j]?.[c];
    if (rounded !== undefined) out.push({ k, exact: exactAt(a, b, i, j, k), rounded });
  });
  return out;
}

// The first depth at which the cell's accumulator leaves the exact sum.
export function firstWrongDepth(path: { k: number; exact: number; rounded: number }[]): number | null {
  const hit = path.find((pt) => pt.rounded !== pt.exact);
  return hit ? hit.k : null;
}

export function num(v: number): string {
  if (!Number.isFinite(v)) return v > 0 ? "overflow" : v < 0 ? "−overflow" : "not a number";
  return Number.isInteger(v)
    ? v.toLocaleString("en-US")
    : v.toLocaleString("en-US", { maximumFractionDigits: 3 });
}

// A table cell: three significant figures at most, so five columns fit.
export function pctShort(x: number): string {
  const v = 100 * x;
  if (v >= 10) return `${v.toFixed(1)}%`;
  if (v >= 0.1) return `${v.toFixed(2)}%`;
  return `${v.toFixed(3)}%`;
}

// A relative error as a percentage, with enough digits to tell 0.034% from 0.
export function pct(x: number | null): string {
  if (x === null) return "none (the formula says nothing here)";
  if (x === 0) return "0%";
  const v = 100 * x;
  if (v >= 100) return `${Math.round(v).toLocaleString("en-US")}%`;
  if (v >= 0.1) return `${v.toFixed(2)}%`;
  if (v >= 0.001) return `${v.toFixed(4)}%`;
  if (v >= 0.000001) return `${v.toFixed(6)}%`;
  return "under 0.000001%";
}

export function cellNote(exact: number, rounded: number, acc: string): string {
  return `exact ${num(exact)}, ${acc} accumulator gives ${num(rounded)}`;
}

// What the run's order of additions is, in the page's words.
export function orderLabel(order: "running" | "chunked", ranks: number): string {
  return order === "chunked"
    ? `each step's ${ranks} ranks summed in fp32, then one addition`
    : "one addition a rank";
}
