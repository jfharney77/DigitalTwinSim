// The same answers as backend/app/radio.py for any distance and body loss, so
// the sliders work on the static site too. The fade counts come from the
// server; test/radioPlan.test.ts holds this file to the Python module.
import type { RadioCase } from "./types";

export interface RadioTable {
  marginAtOneMetreDb: number;
  marginsDb: number[];
  cases: RadioCase[];
  budget: { id: string; value: number }[];
}

export function exponent(table: RadioTable): number {
  return table.budget.find((f) => f.id === "exponent")!.value;
}

/** Mean signal above the weakest usable signal, in dB. */
export function marginAt(table: RadioTable, distanceM: number, bodyDb: number): number {
  return (
    table.marginAtOneMetreDb - bodyDb - 10 * exponent(table) * Math.log10(distanceM)
  );
}

export function distanceAt(table: RadioTable, marginDb: number, bodyDb: number): number {
  return 10 ** ((table.marginAtOneMetreDb - bodyDb - marginDb) / (10 * exponent(table)));
}

export function findCase(
  table: RadioTable,
  motion: string,
  bufferMs: number,
  looks: number,
): RadioCase {
  return table.cases.find(
    (c) => c.motion === motion && c.bufferMs === bufferMs && c.looks === looks,
  )!;
}

/** Dropouts per minute, straight-line on a log scale between the columns.
 *  null below 0 dB, where the mean signal itself is too weak. */
export function dropoutsPerMin(
  table: RadioTable,
  c: RadioCase,
  marginDb: number,
): number | null {
  if (marginDb < 0) return null;
  const m = table.marginsDb;
  let k = m.findIndex((_, i) => i + 1 < m.length && m[i + 1] > marginDb);
  if (k < 0) k = m.length - 2;
  const t = (marginDb - m[k]) / (m[k + 1] - m[k]);
  return 10 ** (Math.log10(c.perMin[k]) * (1 - t) + Math.log10(c.perMin[k + 1]) * t);
}

export interface Fade {
  start: number; // seconds from the left edge
  end: number;
}

export interface Strip {
  points: [number, number][]; // seconds, dB about the mean
  fades: Fade[];
}

/** A window of the recording, centred on its deepest fade as far as the
 *  recording allows. Fades are measured on the whole recording and then
 *  clipped, so one that runs off the edge keeps its length. */
export function stripWindow(
  db: number[],
  stepsPerCycle: number,
  dopplerHz: number,
  windowS: number,
  marginDb: number,
): { strip: Strip; lengths: number[] } {
  const dt = 1 / (stepsPerCycle * dopplerHz);
  const total = (db.length - 1) * dt;
  const deepest = db.indexOf(Math.min(...db)) * dt;
  const left = Math.min(Math.max(deepest - windowS / 2, 0), Math.max(total - windowS, 0));
  const right = left + windowS;
  const limit = -marginDb;

  const points: [number, number][] = [];
  db.forEach((y, i) => {
    const t = i * dt;
    if (t >= left - dt && t <= right + dt) points.push([t - left, y]);
  });

  const fades: Fade[] = [];
  const lengths: number[] = [];
  const add = (a: number, b: number) => {
    if (b <= left || a >= right) return;
    fades.push({ start: Math.max(a, left) - left, end: Math.min(b, right) - left });
    lengths.push(b - a);
  };
  let start = db[0] < limit ? 0 : null;
  for (let i = 1; i < db.length; i++) {
    const cross = () => (i - 1 + (limit - db[i - 1]) / (db[i] - db[i - 1])) * dt;
    if (start === null && db[i] < limit) start = cross();
    else if (start !== null && db[i] >= limit) {
      add(start, cross());
      start = null;
    }
  }
  if (start !== null) add(start, total);
  return { strip: { points, fades }, lengths };
}

/** A rate in words, with no more precision than the model has. */
export function rateText(perMin: number | null): string {
  if (perMin === null) return "no link: the average signal is too weak";
  if (perMin >= 10) return `about ${Math.round(perMin)} dropouts a minute`;
  if (perMin >= 0.95) return `about ${perMin.toFixed(1)} dropouts a minute`;
  const every = 1 / perMin;
  if (every < 90) return `about one dropout every ${every < 10 ? every.toFixed(1) : Math.round(every)} minutes`;
  if (every < 600) return `about one dropout every ${Math.round(every / 60)} hours`;
  return "less than one dropout in ten hours";
}

export function metres(m: number): string {
  return m < 10 ? `${m.toFixed(1)} m` : `${Math.round(m)} m`;
}
