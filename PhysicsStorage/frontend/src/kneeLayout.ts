// DCI-086: the queueing knee as geometry. Pure: no React, no DOM, so the
// drawing in ProductView and the node tests (frontend/test/) read the same
// numbers. Everything here is derived from fields the engine emits; the curve
// is the engine's own formula,
//
//   latency = service_ms × rebuild_factor / (1 − min(d / cap, rho_clamp)) + added_ms
//
// drawn for every offered load d, so the dot (this hour's demand and latency)
// lies on it.
//
// DCI-070 adds two optional shapes, both functions of the clamped utilization
// so this file needs nothing from tail.ts: `queue`, the mean response over the
// service time when the scenario's tail model moves it off 1/(1 − ρ) (c² < 1),
// and `tail`, p99 over the mean, a number or a function, which draws the
// slowest 1% as a second curve in the same band.
import type { SimState } from "./types";

/** The states the helper reads: a SimState, or the trimmed frames of a test. */
export type KneeState = Pick<
  SimState,
  | "tH"
  | "online"
  | "iopsCapacityK"
  | "iopsDemandK"
  | "latencyMs"
  | "saturated"
  | "rebuilding"
  | "serviceMs"
  | "queueFactor"
  | "rebuildFactor"
  | "addedMs"
  | "rhoClamp"
> & {
  /** The engine's p99 for the hour; read only to size the axis for a tail curve. */
  p99Ms?: number;
  /** Set on closed-loop hours only (TI-142). */
  littlesN?: number | null;
  pastClamp?: boolean;
};

/** A multiplier that depends on the clamped utilization. */
export type RhoFn = (rho: number) => number;
/** p99 over the mean: one number at every load, or a function of utilization. */
export type KneeTail = number | RhoFn;

/** Samples along the curve (the corner at the clamp is added exactly). */
export const KNEE_SAMPLES = 120;
/** Hours of earlier dots drawn behind the current one. */
export const TRAIL_HOURS = 12;
/** Hours a ceiling's old position stays as a ghost tick after it jumps. */
export const GHOST_TICK_HOURS = 6;
/** A ceiling change smaller than this share is drift (flash fill), not a jump. */
export const CEILING_JUMP = 0.05;
/** The x axis ends at this multiple of the run's highest ceiling. */
export const X_HEADROOM = 1.25;
/** The y axis spans this many decades above the service time, so its three
 *  ticks are exactly 10 times apart. The clamp's wall is at 50 times; the
 *  rest is room for the rebuild penalty's taller wall. */
export const Y_DECADES = 2;

export interface KneeParams {
  serviceMs: number;
  rebuildFactor: number;
  addedMs: number;
  capK: number;
  clamp: number;
}

export interface KneePoint {
  /** Offered load, kIOPS. */
  dK: number;
  /** Mean latency there, ms. */
  ms: number;
  /** True where the clamp binds: the model's wall, not a real plateau. */
  clamped: boolean;
}

export interface KneeAxes {
  /** Highest ceiling in the run, kIOPS. */
  capMaxK: number;
  xMaxK: number;
  yMinMs: number;
  yMaxMs: number;
  /** Three y ticks, each 10 times the one below. */
  ticksMs: number[];
  /** Set for a run with a closed loop: the x axis is then log, from here. */
  xMinK?: number;
}

/** True on an hour whose load was solved for, not dialled (TI-142). */
export function isClosed(state: KneeState): boolean {
  return state.littlesN != null;
}

export function kneeParams(state: KneeState): KneeParams {
  return {
    serviceMs: state.serviceMs,
    rebuildFactor: state.rebuildFactor,
    addedMs: state.addedMs,
    capK: state.iopsCapacityK,
    // A closed loop is not clamped: its curve runs on to its own dot.
    clamp:
      isClosed(state) && state.iopsCapacityK > 0
        ? Math.max(state.rhoClamp, state.iopsDemandK / state.iopsCapacityK)
        : state.rhoClamp,
  };
}

/** Utilization the queue factor sees at offered load `dK`: clamped. */
export function kneeRho(p: KneeParams, dK: number): number {
  const rho = p.capK > 0 ? dK / p.capK : Number.POSITIVE_INFINITY;
  return Math.min(rho, p.clamp);
}

/**
 * Latency at offered load `dK`. `tail` multiplies the result, so a tail
 * curve (a p99 from DCI-070's queue model) can share the band; 1 is the mean.
 * `queue` replaces the mean's 1/(1 − ρ) when the tail model's c² is below 1.
 */
export function kneeLatency(p: KneeParams, dK: number, tail: KneeTail = 1, queue?: RhoFn): number {
  const rho = kneeRho(p, dK);
  const mean = queue
    ? p.serviceMs * p.rebuildFactor * queue(rho) + p.addedMs
    : (p.serviceMs * p.rebuildFactor) / (1 - rho) + p.addedMs;
  return mean * (typeof tail === "number" ? tail : tail(rho));
}

function sample(p: KneeParams, xMaxK: number, n: number, tail: KneeTail, queue?: RhoFn): KneePoint[] {
  const corner = p.capK * p.clamp;
  const xs: number[] = [];
  for (let i = 0; i < n; i++) xs.push((xMaxK * i) / (n - 1));
  // The corner where the clamp starts to bind, so the wall begins exactly there.
  if (corner > 0 && corner < xMaxK && !xs.some((x) => Math.abs(x - corner) < 1e-9)) {
    xs.push(corner);
    xs.sort((a, b) => a - b);
  }
  return xs.map((dK) => ({
    dK,
    ms: kneeLatency(p, dK, tail, queue),
    clamped: p.capK <= 0 || dK >= corner - 1e-9,
  }));
}

/** The curve the array is on this hour. Empty while it is offline. */
export function kneeCurve(
  state: KneeState,
  xMaxK: number,
  n = KNEE_SAMPLES,
  tail: KneeTail = 1,
  queue?: RhoFn,
): KneePoint[] {
  if (!state.online || xMaxK <= 0) return [];
  return sample(kneeParams(state), xMaxK, n, tail, queue);
}

/** Highest ceiling any online hour of the run had, kIOPS. */
export function maxCeilingK(trace: readonly KneeState[]): number {
  return trace.reduce((m, s) => (s.online ? Math.max(m, s.iopsCapacityK) : m), 0);
}

/**
 * The healthy curve: this hour's service time at the run's highest ceiling
 * with no rebuild penalty. Null when that is the curve the array is on.
 */
export function ghostCurve(
  trace: readonly KneeState[],
  state: KneeState,
  xMaxK: number,
  n = KNEE_SAMPLES,
  tail: KneeTail = 1,
  queue?: RhoFn,
): KneePoint[] | null {
  if (!state.online || xMaxK <= 0) return null;
  const capMaxK = maxCeilingK(trace);
  if (capMaxK <= 0) return null;
  const same =
    state.rebuildFactor === 1 && Math.abs(capMaxK - state.iopsCapacityK) <= capMaxK * 0.005;
  if (same) return null;
  return sample({ ...kneeParams(state), capK: capMaxK, rebuildFactor: 1 }, xMaxK, n, tail, queue);
}

/** One request in flight completes a sliver of the ceiling, so a run with a
 *  closed loop takes a log x axis, from a third of its smallest throughput. */
function closedXMin(online: readonly KneeState[]): { xMinK?: number } {
  if (!online.some(isClosed)) return {};
  const loads = online.map((s) => s.iopsDemandK).filter((k) => k > 0);
  return loads.length > 0 ? { xMinK: Math.min(...loads) / 3 } : {};
}

/**
 * The line X = N / latency (Little's law) across the band: every throughput
 * and latency that N requests in flight allow. It crosses this hour's curve at
 * the dot. Empty for an open-loop hour.
 */
export function littleLine(state: KneeState, axes: KneeAxes, n = KNEE_SAMPLES): KneePoint[] {
  if (!state.online || state.littlesN == null || !axes.xMinK) return [];
  const N = state.littlesN;
  const from = Math.max(axes.xMinK, N / axes.yMaxMs);
  const to = Math.min(axes.xMaxK, N / axes.yMinMs);
  if (!(to > from)) return [];
  return Array.from({ length: n }, (_, i) => {
    const dK = from * (to / from) ** (i / (n - 1));
    return { dK, ms: N / dK, clamped: false };
  });
}

/**
 * The band's axes, fixed for the whole run so the curve moves and they do not.
 * With a `tail` the top makes room for the tail curve's wall and for every
 * hour's reported p99.
 */
export function kneeAxes(
  trace: readonly KneeState[],
  tail: KneeTail = 1,
  queue?: RhoFn,
): KneeAxes | null {
  const online = trace.filter((s) => s.online && s.serviceMs > 0);
  const capMaxK = maxCeilingK(online);
  if (online.length === 0 || capMaxK <= 0) return null;
  const yMinMs = Math.min(...online.map((s) => s.serviceMs));
  // The tallest wall any hour's curve reaches, and the highest dot.
  const top = Math.max(
    ...online.map((s) =>
      Math.max(
        kneeLatency(kneeParams(s), s.iopsCapacityK, 1, queue),
        s.latencyMs,
        tail === 1 ? 0 : kneeLatency(kneeParams(s), s.iopsCapacityK, tail, queue),
        tail === 1 ? 0 : (s.p99Ms ?? 0),
      ),
    ),
  );
  const yMaxMs = Math.max(yMinMs * 10 ** Y_DECADES, top * 1.15);
  return {
    capMaxK,
    xMaxK: capMaxK * X_HEADROOM,
    yMinMs,
    yMaxMs,
    ticksMs: [yMinMs, yMinMs * 10, yMinMs * 100],
    ...closedXMin(online),
  };
}

/** Offered load to a position between x0 and x1: linear, or log with xMinK. */
export function kneeX(dK: number, axes: KneeAxes, x0: number, x1: number): number {
  const lin = axes.xMinK
    ? Math.log(Math.max(dK, axes.xMinK) / axes.xMinK) / Math.log(axes.xMaxK / axes.xMinK)
    : dK / axes.xMaxK;
  const f = Math.max(0, Math.min(1, lin));
  return x0 + (x1 - x0) * f;
}

/** Latency to a position between yBottom and yTop (log). */
export function kneeY(ms: number, axes: KneeAxes, yBottom: number, yTop: number): number {
  const lo = Math.log(axes.yMinMs);
  const hi = Math.log(axes.yMaxMs);
  const f = Math.max(0, Math.min(1, (Math.log(Math.max(ms, 1e-9)) - lo) / (hi - lo)));
  return yBottom + (yTop - yBottom) * f;
}

export interface KneeDot {
  tH: number;
  dK: number;
  ms: number;
  saturated: boolean;
  /** Hours behind the cursor; 0 is the current dot. */
  age: number;
}

/** This hour's dot: demand (held inside the axis) and the latency the engine reported. */
export function kneeDot(state: KneeState, axes: KneeAxes): KneeDot | null {
  if (!state.online) return null;
  return {
    tH: state.tH,
    dK: Math.min(state.iopsDemandK, axes.xMaxK),
    ms: state.latencyMs,
    saturated: state.saturated,
    age: 0,
  };
}

/** The dots of the hours before the cursor, oldest first. */
export function kneeTrail(
  trace: readonly KneeState[],
  cursor: number,
  axes: KneeAxes,
  hours = TRAIL_HOURS,
): KneeDot[] {
  const out: KneeDot[] = [];
  for (let i = Math.max(0, cursor - hours); i < cursor && i < trace.length; i++) {
    const dot = kneeDot(trace[i], axes);
    if (dot) out.push({ ...dot, age: cursor - i });
  }
  return out;
}

/**
 * Where the ceiling stood before its last jump, if that jump is at most
 * `hours` behind the cursor. Null otherwise.
 */
export function ceilingGhostK(
  trace: readonly KneeState[],
  cursor: number,
  hours = GHOST_TICK_HOURS,
): number | null {
  for (let i = Math.min(cursor, trace.length - 1); i > 0 && cursor - i <= hours; i--) {
    const now = trace[i];
    const before = trace[i - 1];
    if (!now.online || !before.online) continue;
    const ref = Math.max(now.iopsCapacityK, before.iopsCapacityK);
    if (ref > 0 && Math.abs(now.iopsCapacityK - before.iopsCapacityK) > ref * CEILING_JUMP) {
      return before.iopsCapacityK;
    }
  }
  return null;
}

/** True when this hour's demand has reached the clamp. */
export function clampBinds(state: KneeState): boolean {
  if (!state.online) return false;
  if (isClosed(state)) return state.pastClamp === true;
  return state.iopsCapacityK <= 0 || state.iopsDemandK / state.iopsCapacityK >= state.rhoClamp;
}

/** Up to three decimals, trailing zeros dropped: 0.065, 0.06, 3.25, 2.4. */
export function fmtMs(ms: number): string {
  return String(Number(ms.toFixed(3)));
}

/** A y-tick label: two significant figures, so 0.65 and 6.5 stay short. */
export function fmtTickMs(ms: number): string {
  return String(Number(ms.toPrecision(2)));
}

/** 400k, 780k, 312.5k. */
export function fmtK(k: number): string {
  return `${Number(k.toFixed(1))}k`;
}

/** A throughput in the closed loop, where it can be a few hundred a second. */
export function fmtIops(k: number): string {
  return k < 10 ? `${Math.round(k * 1000).toLocaleString("en-US")} IOPS` : `${fmtK(Number(k.toFixed(1)))} IOPS`;
}

function fmtRho(rho: number): string {
  // 0.50, 0.98, 0.975: at least two places, a third only when it says something.
  const three = rho.toFixed(3);
  return three.endsWith("0") ? three.slice(0, -1) : three;
}

/**
 * The arithmetic under the dot, on one line:
 * "0.065 ms × 1/(1 − 0.98) = 3.25 ms at 400k of 400k (clamped)".
 * With the tail model's c² below 1 the queue factor is written out in full.
 */
export function kneeCaption(state: KneeState | null, scv = 1): string {
  if (!state) return "";
  if (!state.online) return "offline: no I/O is served, so there is no latency to draw";
  const p = kneeParams(state);
  const rho = kneeRho(p, state.iopsDemandK);
  const parts = [`${fmtMs(p.serviceMs)} ms`];
  if (p.rebuildFactor !== 1) parts.push(`× ${fmtMs(p.rebuildFactor)}`);
  if (scv === 1) parts.push(`× 1/(1 − ${fmtRho(rho)})`);
  // Pollaczek-Khinchine, the mean when the tail model's c² is below 1.
  else parts.push(`× (1 + ${fmtRho(rho)} × ${fmtMs(1 + scv)} / (2 × ${fmtRho(1 - rho)}))`);
  if (p.addedMs >= 0.0005) parts.push(`+ ${fmtMs(p.addedMs)} ms`);
  if (state.littlesN != null) {
    parts.push(`= ${fmtMs(state.latencyMs)} ms · ${Math.round(state.littlesN)} in flight ÷ ${fmtMs(state.latencyMs)} ms = ${fmtIops(state.iopsDemandK)}`);
    return parts.join(" ") + (state.pastClamp ? " (past 98%)" : "");
  }
  parts.push(`= ${fmtMs(state.latencyMs)} ms at ${fmtK(state.iopsDemandK)} of ${fmtK(p.capK)}`);
  return parts.join(" ") + (clampBinds(state) ? " (clamped)" : "");
}
