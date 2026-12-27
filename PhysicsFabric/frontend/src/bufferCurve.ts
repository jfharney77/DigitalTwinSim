// Geometry for the buffer-sharing chart (DCI-139). Pure: every number drawn
// comes from POST /api/buffer; nothing here computes a threshold.

import type { BufferReport, BufferRow } from "./types";

export const CHART_W = 260;
export const CHART_H = 122;
export const PAD_L = 30;
export const PAD_R = 10;
export const PAD_T = 6;
/** Room under the plot for the alpha ticks and the first-pause row. */
export const PAD_B = 30;

/** The alpha stops are powers of two, so they sit evenly spaced. */
export function stopX(index: number, count: number): number {
  if (count < 2) return PAD_L;
  return PAD_L + (index / (count - 1)) * (CHART_W - PAD_L - PAD_R);
}

/** Top of the scale: the largest value drawn, rounded up to a multiple of 10 MB. */
export function scaleMaxMb(report: BufferReport): number {
  let top = report.static.xoffMb;
  for (const row of report.dynamic) {
    top = Math.max(top, row.xoffMb, row.reserveMb ?? 0, row.victimFillMb);
  }
  return Math.max(10, Math.ceil(top / 10) * 10);
}

export function mbY(mb: number, maxMb: number): number {
  const clamped = Math.max(0, Math.min(maxMb, mb));
  return PAD_T + (1 - clamped / maxMb) * (CHART_H - PAD_T - PAD_B);
}

/** Polyline through one column of the table, one point per alpha stop. */
export function seriesPath(values: number[], maxMb: number): string {
  return values
    .map((v, i) => `${i === 0 ? "M" : "L"}${stopX(i, values.length).toFixed(1)},${mbY(v, maxMb).toFixed(1)}`)
    .join(" ");
}

/** Index of the slider stop nearest to alpha (in ratio terms). */
export function stopIndex(rows: BufferRow[], alpha: number): number {
  let best = 0;
  let bestGap = Number.POSITIVE_INFINITY;
  rows.forEach((row, i) => {
    const gap = Math.abs(Math.log2((row.alpha ?? 1) / alpha));
    if (gap < bestGap) {
      best = i;
      bestGap = gap;
    }
  });
  return best;
}

export function yTicks(maxMb: number): number[] {
  const out: number[] = [];
  for (let v = 0; v <= maxMb; v += 10) out.push(v);
  return out;
}

export function alphaLabel(alpha: number): string {
  return Number.isInteger(alpha) ? `${alpha}` : `${alpha}`.replace(/^0\./, ".");
}

export function sendersLabel(firstPause: number | null, maxSenders: number): string {
  return firstPause === null ? `>${maxSenders}` : `${firstPause}`;
}

/** Whole ports that must be hot before a static slice is the larger share:
 *  the smallest integer above P - 1/alpha. */
export function hotPortsForStaticToWin(crossover: number): number {
  return Math.floor(crossover + 1e-9) + 1;
}

/** P - 1/alpha as written in the crossover line: whole when it is whole. */
export function crossoverLabel(crossover: number): string {
  return Number.isInteger(crossover) ? `${crossover}` : crossover.toFixed(2);
}
