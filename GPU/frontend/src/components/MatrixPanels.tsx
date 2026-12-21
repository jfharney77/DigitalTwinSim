import { useMemo, type CSSProperties } from "react";
import type { SimState } from "../types";
import { cellDepths } from "../cellDepths";
import { expectedFetches, fetchCounts, fetchEvents } from "../fetchCounts";
import { rankSlice, sliceMarks, sliceTag } from "../rankSlice";
import { cellNote, roundedAt, type Partials } from "../numerics";

// Renders A (M×K), B (K×N), C (M×N) (spec_02, rectangular per spec_22) with
// tiling overlays (spec_03). With tiling, C fills in tile-by-tile, so each cell
// tracks its own accumulation depth: we replay the trace up to the cursor and
// record, per cell, the highest k reached so far — capped at K, the shared dim.

function partialValue(a: number[][], b: number[][], i: number, j: number, k: number): number {
  let sum = 0;
  for (let kk = 0; kk < k; kk++) sum += a[i][kk] * b[kk][j];
  return sum;
}

function formula(a: number[][], b: number[][], i: number, j: number, k: number): string {
  const terms = a[i].map((_, kk) => {
    const done = kk < k;
    return `${done ? "" : "("}${fmt(a[i][kk])}·${fmt(b[kk][j])}${done ? "" : ")"}`;
  });
  return `[${i}][${j}] = ${terms.join(" + ")}`;
}

function fmt(v: number): string | number {
  return Number.isInteger(v) ? v : v.toFixed(2);
}

function Grid({
  title,
  values,
  tileSize,
  tiled,
  cellClass,
  cellTitle,
  fetch,
  fetchMax = 0,
  marks,
  tag,
  tagTitle,
}: {
  title: string;
  values: number[][];
  tileSize: number;
  tiled: boolean;
  cellClass?: (i: number, j: number) => string;
  cellTitle?: (i: number, j: number) => string;
  // DCI-014: per-element fetch counts; the tint scales with count / fetchMax.
  fetch?: number[][];
  fetchMax?: number;
  // DCI-386: extra classes for the cells of the slice this step consumes, and
  // a short tag for the label line ("columns k 5"). Both absent off compute.
  marks?: (i: number, j: number) => string;
  tag?: string | null;
  tagTitle?: string;
}) {
  const cols = values[0]?.length ?? 0;
  // Rectangular shapes can get wide (spec_22): shrink cells past 8 columns
  // so the three panels stay bounded side by side.
  const compact = cols > 8 || values.length > 8 ? " compact" : "";
  return (
    <div className="matrix">
      <div className="matrix-label">
        <span>
          {title} · {values.length}×{cols}
        </span>
        {tag && (
          <span className="slice-tag" title={tagTitle}>
            {tag}
          </span>
        )}
      </div>
      <div
        className={`matrix-grid${compact}`}
        style={{ gridTemplateColumns: `repeat(${cols}, 1fr)` }}
      >
        {values.flatMap((row, i) =>
          row.map((v, j) => {
            const edge = tiled
              ? `${i % tileSize === 0 && i > 0 ? " tile-top" : ""}${
                  j % tileSize === 0 && j > 0 ? " tile-left" : ""
                }`
              : "";
            const f = fetch?.[i]?.[j] ?? 0;
            const tint =
              fetch && fetchMax > 0 && f > 0
                ? ({ "--fetch": (f / fetchMax).toFixed(3) } as CSSProperties)
                : undefined;
            const mark = marks?.(i, j) ?? "";
            return (
              <div
                key={`${i}-${j}`}
                className={`cell ${cellClass?.(i, j) ?? ""}${edge}${tint ? " fetched" : ""}${mark ? ` ${mark}` : ""}`}
                title={cellTitle?.(i, j)}
                style={tint}
                data-fetch={fetch ? f : undefined}
              >
                {fmt(v)}
              </div>
            );
          }),
        )}
      </div>
    </div>
  );
}

export function MatrixPanels({
  a,
  b,
  trace,
  cursor,
  tileSize,
  aLabel = "A",
  bLabel = "B",
  cLabel = "C",
  numerics = null,
}: {
  a: number[][]; // M×K
  b: number[][]; // K×N
  trace: SimState[];
  cursor: number;
  tileSize: number;
  aLabel?: string;
  bLabel?: string;
  cLabel?: string;
  // DCI-388: the accumulator's partial sums from POST /api/numerics. When
  // present, C shows what that accumulator holds instead of the exact sum.
  numerics?: (Partials & { accDtype: string }) | null;
}) {
  // DCI-014: the fetch events depend only on the trace; the counts on the cursor.
  const events = useMemo(() => fetchEvents(trace), [trace]);
  if (!a.length || !b.length) return null;
  const mRows = a.length; // rows of A and C
  const kDepth = a[0]?.length ?? 0; // shared dim: cols of A, rows of B
  const nCols = b[0]?.length ?? 0; // cols of B and C
  const maxDim = Math.max(mRows, kDepth, nCols);
  const t = tileSize > 0 && tileSize < maxDim ? tileSize : maxDim;
  const tiled = t < maxDim;
  const state = trace[cursor] ?? null;
  const phase = state?.phase ?? "idle";

  const depth = cellDepths(trace, cursor, mRows, nCols, kDepth, t);

  const fetched = fetchCounts(trace, cursor, mRows, kDepth, nCols, t, events);
  const expected = expectedFetches(mRows, nCols, t);
  // Shade against the finished run's maximum so the tint deepens as the run
  // goes on instead of renormalising every step.
  const fetchMax = Math.max(expected.a, expected.b, fetched.max);
  const times = (n: number) => (n === 1 ? "once" : `${n} times`);
  const fetchTitle = (what: string, n: number) =>
    `${what} fetched from memory ${times(n)} so far`;

  // Active tiles from the current state: which blocks are "in shared memory".
  const inActiveC = (i: number, j: number) =>
    state?.tileRow != null &&
    state?.tileCol != null &&
    i >= state.tileRow * t &&
    i < state.tileRow * t + t &&
    j >= state.tileCol * t &&
    j < state.tileCol * t + t;
  const inActiveA = (i: number, j: number) =>
    state?.tileRow != null &&
    state?.kTile != null &&
    i >= state.tileRow * t &&
    i < state.tileRow * t + t &&
    j >= state.kTile * t &&
    j < state.kTile * t + t;
  const inActiveB = (i: number, j: number) =>
    state?.kTile != null &&
    state?.tileCol != null &&
    i >= state.kTile * t &&
    i < state.kTile * t + t &&
    j >= state.tileCol * t &&
    j < state.tileCol * t + t;

  // Loading -> streaming into fast memory (blue); computing -> resident & reused (amber).
  const opClass = phase === "load" ? "op-loading" : "op-active";

  const cExact = (i: number, j: number) => partialValue(a, b, i, j, depth[i][j]);
  const cValue = (i: number, j: number) =>
    (numerics && roundedAt(numerics, i, j, depth[i][j])) ?? cExact(i, j);
  const cWrong = (i: number, j: number) => !!numerics && cValue(i, j) !== cExact(i, j);
  let wrongNow = 0;
  if (numerics)
    for (let i = 0; i < mRows; i++) for (let j = 0; j < nCols; j++) if (cWrong(i, j)) wrongNow++;

  // DCI-386: the outer products this step adds. Columns [k0, k1) of the active
  // A tile times rows [k0, k1) of the active B tile, into the active C tile.
  const slice = rankSlice(state, t, mRows, nCols);
  const kSpan: [number, number] | null = slice ? [slice.k0, slice.k1] : null;
  const products =
    slice && (slice.ranks === 1 ? "one outer product" : `${slice.ranks} outer products at once`);
  const sliceTitle = slice
    ? `This step multiplies ${slice.ranks === 1 ? "column" : "columns"} ${sliceTag(slice)} of ${aLabel} by ${slice.ranks === 1 ? "row" : "rows"} ${sliceTag(slice)} of ${bLabel}: ${products}, ${slice.macs.toLocaleString("en-US")} multiply-adds.`
    : undefined;

  return (
    <div className="panels">
      <Grid
        title={aLabel}
        values={a}
        tileSize={t}
        tiled={tiled}
        cellClass={(i, j) => (inActiveA(i, j) ? opClass : "")}
        cellTitle={(i, j) => fetchTitle(`${aLabel}[${i}][${j}]`, fetched.a[i][j])}
        fetch={fetched.a}
        fetchMax={fetchMax}
        marks={slice && kSpan ? (i, j) => sliceMarks(slice.rows, kSpan, i, j) : undefined}
        tag={slice && `${slice.ranks === 1 ? "column" : "columns"} ${sliceTag(slice)}`}
        tagTitle={sliceTitle}
      />
      <span className="panels-op">×</span>
      <Grid
        title={bLabel}
        values={b}
        tileSize={t}
        tiled={tiled}
        cellClass={(i, j) => (inActiveB(i, j) ? opClass : "")}
        cellTitle={(i, j) => fetchTitle(`${bLabel}[${i}][${j}]`, fetched.b[i][j])}
        fetch={fetched.b}
        fetchMax={fetchMax}
        marks={slice && kSpan ? (i, j) => sliceMarks(kSpan, slice.cols, i, j) : undefined}
        tag={slice && `${slice.ranks === 1 ? "row" : "rows"} ${sliceTag(slice)}`}
        tagTitle={sliceTitle}
      />
      <span className="panels-op">=</span>
      <Grid
        title={cLabel}
        values={a.map((_, i) => b[0].map((_, j) => cValue(i, j)))}
        tileSize={t}
        tiled={tiled}
        cellClass={(i, j) => {
          const d = depth[i][j];
          const base = `${d >= kDepth ? "c-done" : d > 0 ? "c-partial" : "c-blank"}${cWrong(i, j) ? " c-wrong" : ""}`;
          return inActiveC(i, j) ? `${base} c-active` : base;
        }}
        cellTitle={(i, j) => {
          const sum = formula(a, b, i, j, depth[i][j]);
          const off = cWrong(i, j)
            ? `\n${cellNote(cExact(i, j), cValue(i, j), numerics?.accDtype ?? "")}`
            : "";
          return slice && inActiveC(i, j) ? `${sum}${off}\n${sliceTitle}` : `${sum}${off}`;
        }}
        tag={slice && `+= rank-${slice.ranks}`}
        tagTitle={sliceTitle}
      />
      {numerics && (
        <p className="fetch-legend numerics-legend" data-wrong={wrongNow}>
          {`${cLabel} shows what a ${numerics.accDtype} accumulator holds. A marked corner is a cell off the exact sum; hover it for both values.`}
        </p>
      )}
      <p
        className="fetch-legend slice-legend"
        data-ranks={slice?.ranks}
        data-macs={slice?.macs}
        data-k0={slice?.k0}
        data-k1={slice?.k1}
      >
        {`Bracket: the columns of ${aLabel} and rows of ${bLabel} this step multiplies.`}
      </p>
      <p className="fetch-legend" data-a={expected.a} data-b={expected.b}>
        {tiled
          ? `At tile size ${t}, each ${aLabel} element is fetched ${times(expected.a)} and each ${bLabel} element ${times(expected.b)}. `
          : `With one tile, each ${aLabel} and ${bLabel} element is fetched once. `}
        {`With no reuse at all, each ${aLabel} element would be fetched ${times(expected.aNoReuse)} and each ${bLabel} element ${times(expected.bNoReuse)}. Darker cells have crossed from memory more often.`}
      </p>
    </div>
  );
}
