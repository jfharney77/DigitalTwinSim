// DCI-258: reading GET /api/faultrace and laying out its chart. Pure. The
// numbers are the backend's (app/breaker_race.py); this file picks a cell,
// formats it, and turns samples into points on a logarithmic time axis.
import type { RaceCell, RaceOpening, RaceSample, RaceSpread } from "./types";

export function pickCell(cells: RaceCell[], capMf: number, loopUh: number): RaceCell | null {
  return cells.find((c) => c.capMf === capMf && c.loopUh === loopUh) ?? null;
}

export function pickOpening(cell: RaceCell, delayUs: number): RaceOpening | null {
  return cell.sscb.find((o) => o.delayUs === delayUs) ?? null;
}

export function pickSpread(
  spreads: RaceSpread[],
  loopUh: number,
  delayUs: number,
): RaceSpread | null {
  return spreads.find((s) => s.loopUh === loopUh && s.delayUs === delayUs) ?? null;
}

export const fmtAmps = (a: number): string =>
  a >= 1e3 ? `${(a / 1e3).toFixed(a >= 1e4 ? 1 : 2)} kA` : `${Math.round(a)} A`;

export const fmtJoules = (j: number): string =>
  j >= 100 ? `${Math.round(j).toLocaleString("en-US")} J` : `${j.toFixed(1)} J`;

export function fmtSeconds(s: number): string {
  if (s < 1e-3) return `${+(s * 1e6).toPrecision(3)} µs`;
  return `${+(s * 1e3).toPrecision(3)} ms`;
}

export const fmtI2t = (v: number): string =>
  `${(v >= 1000 ? Math.round(v) : +v.toPrecision(3)).toLocaleString("en-US")} A²s`;

// The chart: logarithmic time, linear current.
export interface Frame {
  width: number;
  height: number;
  padLeft: number;
  padRight: number;
  padTop: number;
  padBottom: number;
  tMin: number;
  tMax: number;
  yMax: number;
}

export function xOf(t: number, f: Frame): number {
  const clamped = Math.min(Math.max(t, f.tMin), f.tMax);
  return (
    f.padLeft +
    ((f.width - f.padLeft - f.padRight) * Math.log(clamped / f.tMin)) / Math.log(f.tMax / f.tMin)
  );
}

export function yOf(amps: number, f: Frame): number {
  return f.padTop + (f.height - f.padTop - f.padBottom) * (1 - amps / f.yMax);
}

const pt = (t: number, amps: number, f: Frame): string =>
  `${xOf(t, f).toFixed(1)},${yOf(amps, f).toFixed(1)}`;

// The unprotected discharge, carried flat to the right edge once it has died.
export function unprotectedPoints(samples: RaceSample[], f: Frame): string {
  const pts = samples.filter((s) => s.t >= f.tMin && s.t <= f.tMax).map((s) => pt(s.t, s.amps, f));
  const last = samples[samples.length - 1];
  if (last && last.t < f.tMax) pts.push(pt(f.tMax, last.amps, f));
  return pts.join(" ");
}

// The same current up to the instant the breaker opens, then straight down.
export function interruptedPoints(samples: RaceSample[], o: RaceOpening, f: Frame): string {
  const openS = o.openUs * 1e-6;
  const pts = samples.filter((s) => s.t >= f.tMin && s.t < openS).map((s) => pt(s.t, s.amps, f));
  pts.push(pt(openS, o.openAmps, f), pt(openS, 0, f));
  return pts.join(" ");
}

// One sentence on what the capacitance did and did not change.
export function spreadSentence(s: RaceSpread, capChoices: number[]): string {
  const lo = Math.min(...capChoices);
  const hi = Math.max(...capChoices);
  const pct = s.spreadPercent < 0.1 ? s.spreadPercent.toFixed(2) : s.spreadPercent.toFixed(1);
  return (
    `From ${lo} to ${hi} mF at this inductance and delay, the unprotected peak goes from ` +
    `${fmtAmps(s.leastPeakAmps)} to ${fmtAmps(s.mostPeakAmps)} and the opening current moves by ${pct}%.`
  );
}
