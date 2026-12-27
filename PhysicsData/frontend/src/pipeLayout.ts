// DCI-081: the geometry of the pipeline row on DataView, as plain data.
//
// The engine already emits everything the theory-of-constraints story needs
// (stageRatesTbh, stageBacklogsTb, bottleneck, limiter, throughputTbh,
// freshnessLagH). This module turns one frame of it into a drawing:
// connectors as thick as each stage's rate, a pile in front of every stage
// that holds backlog, a crown on whatever sets the pace, a dotted outline on
// a stage that is the slowest but not binding, and Little's law as one line.
//
// It is pure: no DOM, no React, no clock. DataView draws only what
// pipeLayout() returns, and test/pipeLayout.test.ts checks it against frames
// saved from the engine. All coordinates are in the anatomy map's own units
// (DataView adds its margin).

import type { DataMap, MapRegion, SimEvent, SimState, Workload } from "./types";

/** The pipeline row, left to right. The four in the middle are the engine's STAGES. */
export const PIPE_ORDER = ["sources", "ingest", "process", "index", "serve", "gpus"] as const;
export const PIPE_STAGES = ["ingest", "process", "index", "serve"] as const;

// Drawing constants, in map units. They are layout choices, not physics.
export const THICK_MIN = 1.0; // a connector never vanishes
export const THICK_SPAN = 9.0; // thickness added at the trace's highest rate
export const PILE_SPILL = 3.0; // how far a pile reaches into the upstream block
export const PILE_MAX = 14.0; // tallest pile, at the trace's largest backlog
export const LABEL_BAND = 3.4; // top of a block, kept clear for its label

export interface PipeScale {
  /** Highest stage or arrival rate anywhere in the trace, TB/h. */
  maxRate: number;
  /** Largest single-stage backlog anywhere in the trace, TB. */
  pileRef: number;
}

export interface PipeConnector {
  from: string;
  to: string;
  x: number;
  y: number;
  w: number;
  /** Capacity: the rate of the stage this connector leaves, on the trace's scale. */
  thick: number;
  /** What is actually flowing, same scale; 0 upstream of the limiter. */
  flowThick: number;
  rateTbh: number;
}

export interface PipePile {
  stage: string;
  x: number;
  y: number;
  w: number;
  h: number;
  tb: number;
  label: string;
}

export interface PipeGeom {
  connectors: PipeConnector[];
  piles: PipePile[];
  /** Absent only when there is no pipe to draw. */
  crown?: { regionId: string; caption: string };
  slowest?: { regionId: string; caption: string };
  caption: string;
}

export const EMPTY_PIPE: PipeGeom = { connectors: [], piles: [], caption: "" };

/** One decimal when the value has one, none when it is whole: 240, 15.5. */
export function fmtQty(v: number): string {
  const r = Math.round(v * 10) / 10;
  return Number.isInteger(r) ? String(r) : r.toFixed(1);
}

export function thick(rate: number, maxRate: number): number {
  if (!(maxRate > 0)) return THICK_MIN;
  return THICK_MIN + (THICK_SPAN * Math.max(0, rate)) / maxRate;
}

/** Square root, so a 21 TB pile is still visible beside a 240 TB one. */
export function pileH(tb: number, pileRef: number, maxH: number = PILE_MAX): number {
  if (!(tb > 0) || !(pileRef > 0)) return 0;
  return Math.min(maxH, maxH * Math.sqrt(tb / pileRef));
}

export function totalBacklogTb(state: SimState): number {
  let total = 0;
  for (const s of PIPE_STAGES) total += state.stageBacklogsTb[s] ?? 0;
  return total;
}

/** The arrival rate in force at hour tH: the last set-workload event at or before it. */
export function arrivalAt(workload: Workload, events: SimEvent[], tH: number): number {
  let rate = workload.rawArrivalTbh;
  const ordered = [...events].sort((a, b) => a.atH - b.atH);
  for (const ev of ordered) {
    if (ev.atH > tH) break;
    if (ev.action === "set-workload" && ev.workload) rate = ev.workload.rawArrivalTbh;
  }
  return rate;
}

/**
 * The scale is taken from the whole trace, never from one frame, so widths
 * stand still while the cursor moves and a width change means a rate change.
 */
export function pipeScale(trace: SimState[], arrivalRates: number[] = []): PipeScale {
  let maxRate = 0;
  let pileRef = 0;
  for (const a of arrivalRates) maxRate = Math.max(maxRate, a);
  for (const s of trace) {
    for (const st of PIPE_STAGES) {
      maxRate = Math.max(maxRate, s.stageRatesTbh[st] ?? 0);
      pileRef = Math.max(pileRef, s.stageBacklogsTb[st] ?? 0);
    }
  }
  return { maxRate, pileRef };
}

export function littlesCaption(state: SimState): string {
  const total = totalBacklogTb(state);
  if (!(total > 0)) return `nothing waiting: data is ${state.freshnessLagH.toFixed(1)} h stale`;
  return (
    `${fmtQty(total)} TB waiting ÷ ${fmtQty(state.throughputTbh)} TB/h` +
    ` = ${state.freshnessLagH.toFixed(1)} h stale`
  );
}

/**
 * @param arrivalTbh the workload's arrival rate at this frame. The frame does
 *   not carry it; when it is not given, or when nothing is waiting and no
 *   stage limits, the frame's throughput is the arrival rate.
 */
export function pipeLayout(
  map: DataMap,
  state: SimState | null,
  scale: PipeScale,
  arrivalTbh?: number,
): PipeGeom {
  if (!state || !(scale.maxRate > 0)) return EMPTY_PIPE;
  const byId = new Map<string, MapRegion>(map.regions.map((r) => [r.id, r]));
  const row: MapRegion[] = [];
  for (const id of PIPE_ORDER) {
    const r = byId.get(id);
    if (!r) return EMPTY_PIPE;
    row.push(r);
  }
  const total = totalBacklogTb(state);
  // No pipeline activity at all: no pipe, rather than zero-width pipes.
  if (!(state.throughputTbh > 0) && !(total > 0) && !(arrivalTbh && arrivalTbh > 0)) {
    return EMPTY_PIPE;
  }

  const idle = state.limiter === "arrival" && !(total > 0);
  const arrival = idle || arrivalTbh === undefined ? state.throughputTbh : arrivalTbh;
  const limiterIdx = state.limiter === "arrival" ? 0 : PIPE_ORDER.indexOf(state.limiter as never);

  const connectors: PipeConnector[] = [];
  for (let i = 0; i < row.length - 1; i++) {
    const a = row[i];
    const b = row[i + 1];
    const rate = i === 0 ? arrival : state.stageRatesTbh[a.id] ?? 0;
    const t = thick(rate, scale.maxRate);
    const x = a.x + a.w;
    connectors.push({
      from: a.id,
      to: b.id,
      x,
      y: a.y + a.h / 2 - t / 2,
      w: Math.max(0, b.x - x),
      thick: t,
      // Downstream of the limiter every connector carries the throughput;
      // the room between it and the pipe wall is capacity nobody is using.
      flowThick:
        limiterIdx >= 0 && i >= limiterIdx
          ? Math.min(t, thick(state.throughputTbh, scale.maxRate))
          : 0,
      rateTbh: rate,
    });
  }

  const piles: PipePile[] = [];
  for (let i = 1; i < row.length - 1; i++) {
    const r = row[i];
    const up = row[i - 1];
    const tb = state.stageBacklogsTb[r.id] ?? 0;
    if (!(tb > 0)) continue;
    // The pile stands in the gap and leans into the upstream block, below
    // the band that block keeps for its label.
    const maxH = Math.max(0, Math.min(PILE_MAX, up.h - LABEL_BAND));
    const h = pileH(tb, scale.pileRef, maxH);
    const w = r.x - (up.x + up.w) + PILE_SPILL;
    piles.push({
      stage: r.id,
      x: r.x - w,
      y: r.y + r.h - h,
      w,
      h,
      tb,
      label: `${fmtQty(tb)} TB`,
    });
  }

  const crown =
    state.limiter === "arrival"
      ? { regionId: "sources", caption: "arrivals set the pace" }
      : { regionId: state.limiter, caption: "sets the pace" };
  const slowest =
    state.bottleneck !== state.limiter && byId.has(state.bottleneck)
      ? { regionId: state.bottleneck, caption: "slowest, not binding" }
      : undefined;

  return { connectors, piles, crown, slowest, caption: littlesCaption(state) };
}
