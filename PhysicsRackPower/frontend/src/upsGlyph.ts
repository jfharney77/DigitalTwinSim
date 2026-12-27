// DCI-095: the geometry of the two drawings in UpsPanel, with no DOM, so it
// can be checked under node (test/upsGlyph.test.ts). Everything here is read
// from fields the engine already reports; nothing is recomputed from the
// battery model.
import type { SimState } from "./types";

export type UpsFrame = Pick<
  SimState,
  | "t"
  | "utilityOn"
  | "rackPowered"
  | "chargePct"
  | "batteryWhRemaining"
  | "predictedRuntimeMin"
  | "actualRuntimeMin"
  | "selfTested"
>;

// The engine quotes 9,999 min when there is no load to divide by
// (engine.RUNTIME_CAP_MIN). Such a frame has no runtime to draw.
export const RUNTIME_CAP_MIN = 9999;
// The largest pack the config offers (models.UPS_WH_TIERS) is 100 units wide.
export const LARGEST_PACK_WH = 2000;
export const PACK_FULL_UNITS = 100;
// One point per this many seconds is enough for a straight-ish line.
export const THIN_S = 10;

export interface PackGeom {
  outlineW: number; // nameplate capacity
  trueW: number; // what the faded pack holds when full
  fillW: number; // charge left, inside the true block
  believedW: number; // what the front panel takes "full" to mean
}

/** Widths in units where the largest pack tier is 100 wide. */
export function packGeometry(
  nameplateWh: number,
  capacityFraction: number,
  chargePct: number,
  selfTested: boolean,
): PackGeom {
  const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
  const outlineW = (PACK_FULL_UNITS * Math.max(0, nameplateWh)) / LARGEST_PACK_WH;
  const trueW = outlineW * clamp01(capacityFraction);
  const fillW = trueW * clamp01(chargePct / 100);
  return { outlineW, trueW, fillW, believedW: selfTested ? trueW : outlineW };
}

export interface Countdown {
  outageStart: number | null; // trace seconds when the utility first failed
  actual: [number, number][]; // (minutes into the outage, minutes left)
  predicted: [number, number][];
  dark: number | null; // minutes into the outage when the rack went dark
  started: boolean; // the cursor has reached the outage
  // Where the cursor sits on the two lines; null before the outage, and
  // after the utility has come back.
  dot: { x: number; actual: number; predicted: number } | null;
  // Before the outage: the two runtimes at the cursor, for the y-axis ticks.
  ticks: { actual: number; predicted: number } | null;
  // How fast the panel's clock runs against the true one, from the points
  // themselves: the start of the outage when the trace has one, else the
  // cursor's two readouts.
  ratio: number | null;
  axisMax: number; // minutes: one scale for both axes
}

const hasRuntime = (f: UpsFrame) =>
  f.predictedRuntimeMin < RUNTIME_CAP_MIN && f.actualRuntimeMin < RUNTIME_CAP_MIN;

/** The first outage in the trace as two lines of minutes left. */
export function countdown(trace: UpsFrame[], cursor: number): Countdown {
  const at = trace[Math.min(Math.max(cursor, 0), trace.length - 1)];
  const i0 = trace.findIndex((f) => !f.utilityOn && f.rackPowered);
  const out: Countdown = {
    outageStart: null,
    actual: [],
    predicted: [],
    dark: null,
    started: false,
    dot: null,
    ticks: null,
    ratio: null,
    axisMax: 1,
  };
  const ratioOf = (p: number, a: number) => (a > 0 && p > 0 ? p / a : null);

  if (i0 >= 0) {
    const t0 = trace[i0].t;
    out.outageStart = t0;
    let lastT = -Infinity;
    let end = trace.length - 1; // last index that belongs to this outage
    for (let i = i0; i < trace.length; i++) {
      const f = trace[i];
      const x = (f.t - t0) / 60;
      if (f.utilityOn) {
        end = i - 1;
        break;
      }
      if (!f.rackPowered) {
        out.dark = x;
        out.actual.push([x, 0]);
        out.predicted.push([x, 0]);
        end = i;
        break;
      }
      if (!hasRuntime(f)) continue;
      const next = trace[i + 1];
      const lastOfOutage = !next || next.utilityOn || !next.rackPowered;
      if (f.t - lastT >= THIN_S || lastOfOutage) {
        out.actual.push([x, f.actualRuntimeMin]);
        out.predicted.push([x, f.predictedRuntimeMin]);
        lastT = f.t;
      }
    }
    out.started = !!at && at.t >= t0;
    if (out.started && at) {
      const idx = trace.indexOf(at);
      if (out.dark !== null && idx >= end) {
        out.dot = { x: out.dark, actual: 0, predicted: 0 };
      } else if (idx <= end && hasRuntime(at)) {
        out.dot = {
          x: (at.t - t0) / 60,
          actual: at.actualRuntimeMin,
          predicted: at.predictedRuntimeMin,
        };
      }
    }
  }

  if (!out.started && at && at.rackPowered && hasRuntime(at)) {
    out.ticks = { actual: at.actualRuntimeMin, predicted: at.predictedRuntimeMin };
  }

  // The readouts are rounded to 0.1 min, so the quotient of two small ones
  // near the end of the outage is noise (0.3 / 0.2). The first point of the
  // outage carries the largest values and the least rounding error.
  // It is used before the outage too when the trace holds one, so the
  // figure does not change by a rounding step as the cursor crosses into it.
  // Not across a self-test, though: that changes what the panel believes.
  const sameBelief = i0 >= 0 && !!at && trace[i0].selfTested === at.selfTested;
  if (out.actual.length > 0 && (out.started || sameBelief)) {
    out.ratio = ratioOf(out.predicted[0][1], out.actual[0][1]);
  }
  if (out.ratio === null && out.ticks) {
    out.ratio = ratioOf(out.ticks.predicted, out.ticks.actual);
  }

  const lastX = out.actual.length ? out.actual[out.actual.length - 1][0] : 0;
  out.axisMax = Math.max(
    1,
    lastX,
    out.started ? (out.predicted[0]?.[1] ?? 0) : 0,
    out.started ? (out.actual[0]?.[1] ?? 0) : 0,
    out.ticks?.predicted ?? 0,
    out.ticks?.actual ?? 0,
  );
  return out;
}

/** A round axis top at or above the value: 1, 2, 5, 10, 15, 20, 30, ... */
export function niceMax(v: number): number {
  for (const step of [1, 2, 5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 360, 480]) {
    if (v <= step) return step;
  }
  return Math.ceil(v / 120) * 120;
}

/** "31 % fast" from a 1.31 ratio; null when the clocks agree to the percent. */
export function fastPct(ratio: number | null): number | null {
  if (ratio === null) return null;
  const pct = Math.round((ratio - 1) * 100);
  return pct > 0 ? pct : null;
}
