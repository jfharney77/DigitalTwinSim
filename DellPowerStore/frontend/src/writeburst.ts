// Drawing helpers for the write-burst lab: pure functions, no DOM, so they
// run under Node's test runner (test/writeburst.test.ts). The model itself is
// backend/app/writeburst.py; nothing here computes a rate or a level.
import type { BurstCase } from "./types.ts";

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

// "x,y x,y ..." for an SVG polyline: time across the box, value up it.
export function polyline(
  times: number[],
  values: number[],
  box: Box,
  xMax: number,
  yMax: number,
): string {
  const n = Math.min(times.length, values.length);
  const out: string[] = [];
  for (let i = 0; i < n; i++) {
    const px = box.x + (xMax > 0 ? Math.min(times[i] / xMax, 1) : 0) * box.w;
    const py =
      box.y + box.h - (yMax > 0 ? Math.min(Math.max(values[i] / yMax, 0), 1) : 0) * box.h;
    out.push(`${px.toFixed(1)},${py.toFixed(1)}`);
  }
  return out.join(" ");
}

// Where a value sits on the box's vertical axis.
export function yAt(value: number, box: Box, yMax: number): number {
  return box.y + box.h - (yMax > 0 ? Math.min(Math.max(value / yMax, 0), 1) : 0) * box.h;
}

export function xAt(t: number, box: Box, xMax: number): number {
  return box.x + (xMax > 0 ? Math.min(Math.max(t / xMax, 0), 1) : 0) * box.w;
}

// Round tick positions from zero: at most `count` steps of 1, 2 or 5 x 10^n.
export function ticks(max: number, count = 5): number[] {
  if (!(max > 0)) return [0];
  const raw = max / count;
  const pow = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 5, 10].map((m) => m * pow).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = 0; v <= max + 1e-9; v += step) out.push(Number(v.toFixed(6)));
  return out;
}

// 6, 5.3, 196: one decimal where there is one.
export function num(v: number): string {
  const r = Math.round(v * 10) / 10;
  return Number.isInteger(r) ? String(r) : r.toFixed(1);
}

export function seconds(v: number | null, never = "never"): string {
  return v === null ? never : `${num(v)} s`;
}

export function findCase(
  cases: BurstCase[],
  dataId: string,
  nodes: number,
): BurstCase | null {
  return cases.find((c) => c.dataId === dataId && c.nodes === nodes) ?? null;
}

// The top of the rate axis: room above whichever of the two rates is higher.
export function rateAxisMax(burstRate: number, destageRate: number): number {
  return Math.ceil(Math.max(burstRate, destageRate) * 1.15);
}

// One sentence for a screen reader, since the curves are not text.
export function describeCase(c: BurstCase, burstRate: number, lengthS: number): string {
  const head = `A ${num(burstRate)} GB/s burst for ${num(lengthS)} seconds against a destage rate of ${num(c.destageRate)} GB/s.`;
  if (!c.fills) return `${head} The cache stays empty and the host rate stays at ${num(burstRate)} GB/s.`;
  return (
    `${head} The cache peaks at ${num(c.peakCacheGb)} GB and drains in ${num(c.drainS)} seconds; ` +
    `${num(c.acknowledgedGb)} of ${num(c.offeredGb)} GB are acknowledged.`
  );
}
