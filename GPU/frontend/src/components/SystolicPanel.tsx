import { useEffect, useState } from "react";
import type { SimState, TensorSpec } from "../types";
import { accumulated, beatAt, beatWindow, cellAt, gridFor, runAt } from "../systolic";
import { useStepFraction } from "../useStepFraction";
import { InfoDot } from "./InfoDot";

// DCI-360: an MMA step opened into a grid of multiply-add cells. spec_23
// paints the whole SM one colour for the step; this shows the step from the
// inside as a generic systolic matrix engine: A's values move right, B's move
// down, one cell a beat, and each cell adds the products that meet in it.
// The beats are sub-ticks of one trace state. Nothing here is a new state,
// and the engine does not know the panel exists.

function fmt(v: number | undefined): string {
  if (v === undefined) return "";
  return Number.isInteger(v) ? String(v) : v.toFixed(1);
}

export function SystolicPanel({
  trace,
  cursor,
  a,
  b,
  tileSize,
  tensor,
  opIndex,
  running,
  stepMs,
}: {
  trace: SimState[];
  cursor: number;
  a: number[][]; // M×K, the operands the matrix panels show
  b: number[][]; // K×N
  tileSize: number;
  tensor: TensorSpec | null | undefined;
  opIndex: number | null; // the op those operands belong to (null: plain matmul)
  running: boolean;
  stepMs: number; // how long the playback clock holds one state
}) {
  const mRows = a.length;
  const kDepth = a[0]?.length ?? 0;
  const nCols = b[0]?.length ?? 0;
  const maxDim = Math.max(mRows, kDepth, nCols);
  const t = tileSize > 0 && tileSize < maxDim ? tileSize : maxDim;
  const mmaM = tensor?.mmaM ?? 16;
  const mmaN = tensor?.mmaN ?? 16;

  // The step to draw: the one at the cursor, else the last MMA step before it
  // (shown finished), else the first one still to come (shown empty). Keeping
  // the panel up between MMA steps stops the page jumping on every load.
  const mine = (i: number) =>
    !!trace[i]?.mma &&
    trace[i].phase === "compute" &&
    (trace[i].opIndex ?? null) === opIndex;
  let shown = -1;
  let when: "now" | "past" | "next" = "now";
  if (mine(cursor)) shown = cursor;
  else {
    for (let i = Math.min(cursor, trace.length - 1); i >= 0 && shown < 0; i--)
      if (mine(i)) shown = i;
    if (shown >= 0) when = "past";
    else {
      for (let i = cursor + 1; i < trace.length && shown < 0; i++) if (mine(i)) shown = i;
      when = "next";
    }
  }

  const playing = running && when === "now";
  const fraction = useStepFraction(playing, shown, stepMs);
  // Paused: the reader scrubs beats by hand. Cleared when the step changes.
  const [scrub, setScrub] = useState<number | null>(null);
  useEffect(() => setScrub(null), [shown, trace]);

  const grid = shown >= 0 ? gridFor(trace[shown], t, mRows, nCols, mmaM, mmaN) : null;
  const win = grid ? beatWindow(trace, shown, grid.rows, grid.cols) : null;
  const run = grid ? runAt(trace, shown) : null;
  if (!grid || !win || !run) return null;

  const R = grid.rows;
  const C = grid.cols;
  const rest =
    when === "past" ? win.to : when === "next" ? win.from : Math.round((win.from + win.to) / 2);
  const elapsed =
    playing && fraction !== null
      ? beatAt(win, fraction)
      : Math.max(win.from, Math.min(win.to, scrub ?? rest));

  const cell = Math.max(R, C) > 8 ? 18 : 24;
  const left = 34;
  const top = 24;
  const W = left + C * cell + 8;
  const H = top + R * cell + 8;

  let working = 0;
  let finished = 0;
  const cells = [];
  for (let i = 0; i < R; i++)
    for (let j = 0; j < C; j++) {
      const acc = accumulated(i, j, elapsed, win.K);
      const busyNow = elapsed > 0 && cellAt(i, j, elapsed - 1, win.K) !== null;
      const done = acc >= win.K;
      if (busyNow) working++;
      if (done) finished++;
      cells.push(
        <rect
          key={`${i}-${j}`}
          className={`pe-cell${done ? " done" : acc > 0 ? " part" : ""}${busyNow ? " busy" : ""}`}
          x={left + j * cell + 1}
          y={top + i * cell + 1}
          width={cell - 2}
          height={cell - 2}
          rx={2}
          style={
            done || acc === 0
              ? undefined
              : ({ "--acc": (acc / win.K).toFixed(3) } as React.CSSProperties)
          }
          data-acc={acc}
        />,
      );
    }

  // The value that entered each row (from A) and column (from B) on the beat
  // just played: rank (elapsed - 1) - i for row i.
  const edge = (offset: number): number | null => {
    const k = elapsed - 1 - offset;
    return elapsed > 0 && k >= 0 && k < win.K ? run.k0 + k : null;
  };
  const aIn = Array.from({ length: R }, (_, i) => {
    const k = edge(i);
    return k === null ? "" : fmt(a[grid.r0 + i]?.[k]);
  });
  const bIn = Array.from({ length: C }, (_, j) => {
    const k = edge(j);
    return k === null ? "" : fmt(b[k]?.[grid.c0 + j]);
  });

  const pct = (100 * win.busy).toFixed(1);
  const stepNo = shown - run.first + 1;

  return (
    <figure
      className="pe-panel"
      data-rows={R}
      data-cols={C}
      data-cells={R * C}
      data-beats={win.total}
      data-busy={pct}
      data-when={when}
    >
      <div className="pe-head">
        <strong>Inside the MMA step</strong>
        <InfoDot title="the matrix engine grid">
          A generic matrix engine drawn as a systolic array. Real tensor cores
          are not documented to work this way; matrix engines such as
          Google&apos;s TPU are. The beat count is illustrative.
        </InfoDot>
      </div>
      <svg
        className="pe-grid"
        viewBox={`0 0 ${W} ${H}`}
        width={W}
        height={H}
        role="img"
        aria-label={`Matrix engine grid, ${R} by ${C} cells, after beat ${elapsed} of ${win.total}: ${working} cells multiplying, ${finished} finished. Values of A enter from the left and move right; values of B enter from the top and move down.`}
      >
        <rect className="pe-bg" x={0} y={0} width={W} height={H} rx={3} />
        <text className="pe-axis" x={left - 6} y={top - 9} textAnchor="end">
          B↓ A→
        </text>
        {bIn.map((v, j) => (
          <text
            key={`b${j}`}
            className="pe-edge"
            x={left + j * cell + cell / 2}
            y={top - 6}
            textAnchor="middle"
          >
            {v}
          </text>
        ))}
        {aIn.map((v, i) => (
          <text
            key={`a${i}`}
            className="pe-edge"
            x={left - 6}
            y={top + i * cell + cell / 2 + 3}
            textAnchor="end"
          >
            {v}
          </text>
        ))}
        {cells}
      </svg>
      <label className="pe-scrub">
        <span className="pe-now">
          Beat {elapsed} of {win.total}
        </span>
        <input
          type="range"
          min={win.from}
          max={win.to}
          step={1}
          value={elapsed}
          disabled={playing}
          aria-label={`Beat within this step, ${win.from} to ${win.to}`}
          onChange={(e) => setScrub(Number(e.target.value))}
        />
      </label>
      <figcaption className="mini pe-caption">
        {when === "past" && "The last MMA step, finished. "}
        {when === "next" && "The first MMA step, before it starts. "}
        {`A ${R} × ${C} grid of multiply-add cells. ${R === 1 ? "The row" : "Rows"} of A ${R === 1 ? "enters" : "enter"} from the left and ${C === 1 ? "the column" : "columns"} of B from the top, each one beat behind the one before, and every value moves one cell a beat. `}
        {run.steps > 1
          ? `This tile's ${run.steps} steps follow each other with nothing to reload, so the grid keeps its sums and this is step ${stepNo}: ${win.K} ranks in ${win.total} beats. `
          : `${win.K === 1 ? "One rank" : `${win.K} ranks`} in ${win.total} beats. `}
        {`Each cell multiplies on ${win.K} of the ${win.total}: grid busy ${pct}% (illustrative). `}
        {run.steps === 1 &&
          win.K < kDepth &&
          "The next ranks are not loaded yet, so the grid drains and refills for each step. "}
        {grid.grids > 1 &&
          `The tile is ${grid.tileRows} × ${grid.tileCols} and takes ${grid.grids} grids of at most ${mmaM} × ${mmaN}; one is drawn. `}
      </figcaption>
    </figure>
  );
}
