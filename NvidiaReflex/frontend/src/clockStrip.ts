// Pure geometry-free helpers for the click's clock strip (DCI-211): which
// bars each lane draws, where the gap is, and how long the axis must be.
// Every number comes from a mode row's spans, which the engine computed.

import type { ModeRow } from "./types";

export interface LaneBar {
  stage: string;
  start: number;
  end: number;
  // How long this bar runs alongside the one before it: the hatched sliver is
  // [start, start + overlapMs].
  overlapMs: number;
  reached: boolean;
}

export interface GapBar {
  start: number;
  end: number;
  backPressureMs: number;
  queueMs: number;
  reached: boolean;
}

// The hand-off is not work, so it is drawn as a gap, never as a bar. A stage
// the trace has not reached yet is marked, and the strip draws it greyed.
export function laneBars(row: ModeRow, reached: ReadonlySet<string>): LaneBar[] {
  return row.spansMs
    .filter((s) => s.stage !== "queue" && s.endMs > s.startMs)
    .map((s) => ({
      stage: s.stage,
      start: s.startMs,
      end: s.endMs,
      overlapMs: s.overlapMs,
      reached: reached.has(s.stage),
    }));
}

export function gapBar(row: ModeRow, reached: ReadonlySet<string>): GapBar | null {
  const q = row.spansMs.find((s) => s.stage === "queue");
  if (!q || q.endMs <= q.startMs) return null;
  return {
    start: q.startMs,
    end: q.endMs,
    backPressureMs: row.backPressureMs,
    queueMs: row.queueMs,
    reached: reached.has("queue"),
  };
}

export function laneEnd(row: ModeRow): number {
  return Math.max(...row.spansMs.map((s) => s.endMs));
}

export function overlapSum(bars: LaneBar[]): number {
  return bars.reduce((t, b) => t + b.overlapMs, 0);
}

// The wrong answer: the stage times added up.
export function sumGhost(row: ModeRow): number {
  return row.stageSumMs;
}

// One scale for every setting, so switching rows does not rescale the strip.
export function axisMax(rows: ModeRow[]): number {
  return Math.max(...rows.map(sumGhost));
}

// The two lanes for a chosen row of the mode table: Reflex off under the same
// bottleneck below, and above it the chosen setting (Reflex on when the chosen
// row is the off row itself).
export function lanesFor(
  rows: ModeRow[],
  selectedId: string | null,
  bottleneck: ModeRow["bottleneck"],
): [ModeRow, ModeRow] | null {
  const chosen = rows.find((r) => r.id === selectedId);
  const side = chosen?.bottleneck ?? bottleneck;
  const of = (mode: ModeRow["mode"]) =>
    rows.find((r) => r.bottleneck === side && r.mode === mode);
  const off = of("off");
  const top = chosen && chosen.mode !== "off" ? chosen : of("reflex");
  return top && off ? [top, off] : null;
}
