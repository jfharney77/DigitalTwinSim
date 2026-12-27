// Pure geometry and wording for the two charts added by DCI-309 (fan curves
// against the vent) and DCI-333 (the supply's tolerance envelope). No React,
// no DOM: tested by charts.test.ts against figures saved from the backend.

import type { CurvePoint, Envelope, IntakeCurve } from "./types";

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Mark {
  x: number;
  y: number;
  label: string;
}

export const linear = (lo: number, hi: number, a: number, b: number) => (v: number) =>
  a + ((v - lo) / (hi - lo)) * (b - a);

export const logarithmic = (lo: number, hi: number, a: number, b: number) => (v: number) =>
  a + (Math.log(v / lo) / Math.log(hi / lo)) * (b - a);

const r1 = (n: number) => Math.round(n * 10) / 10;

export function path(points: { x: number; y: number }[]): string {
  return points.map((p, i) => `${i ? "L" : "M"}${r1(p.x)} ${r1(p.y)}`).join(" ");
}

// Push labels apart vertically so no two sit closer than `gap`, keeping
// their order and staying inside [top, bottom].
export function spread(ys: number[], gap: number, top: number, bottom: number): number[] {
  const order = ys.map((y, i) => ({ y, i })).sort((a, b) => a.y - b.y);
  let floor = top;
  for (const o of order) {
    o.y = Math.max(o.y, floor);
    floor = o.y + gap;
  }
  let ceiling = bottom;
  for (const o of [...order].reverse()) {
    o.y = Math.min(o.y, ceiling);
    ceiling = o.y - gap;
  }
  const out = new Array<number>(ys.length);
  for (const o of order) out[o.i] = o.y;
  return out;
}

// --- DCI-309: flow against case pressure -----------------------------------

export interface FanChart {
  box: Box;
  maxCfm: number;
  maxPa: number;
  curves: { loading: number; d: string; label: Mark; dot: { x: number; y: number } }[];
  vent: { d: string; label: Mark };
  xTicks: Mark[];
  yTicks: Mark[];
}

export function fanChart(curves: IntakeCurve[], vent: CurvePoint[], box: Box): FanChart {
  const maxPa = Math.max(...vent.map((p) => p.pressurePa));
  const top = Math.max(...curves.flatMap((c) => c.points.map((p) => p.cfm)));
  const maxCfm = Math.ceil(top / 100) * 100;
  const sx = linear(0, maxPa, box.x, box.x + box.w);
  const sy = linear(0, maxCfm, box.y + box.h, box.y);
  const line = (pts: CurvePoint[]) =>
    path(pts.filter((p) => p.cfm <= maxCfm).map((p) => ({ x: sx(p.pressurePa), y: sy(p.cfm) })));
  // Each fan curve is named at its left end, where the five are furthest apart.
  const starts = spread(curves.map((c) => sy(c.points[0].cfm)), 11, box.y + 4, box.y + box.h - 4);
  const ventInside = vent.filter((p) => p.cfm <= maxCfm);
  const ventEnd = ventInside[ventInside.length - 1];
  return {
    box,
    maxCfm,
    maxPa,
    curves: curves.map((c, i) => ({
      loading: c.loading,
      d: line(c.points),
      label: { x: box.x - 6, y: starts[i], label: `${c.loadingName}, ${Math.round(c.operating.cfm)} CFM` },
      dot: { x: sx(c.operating.pressurePa), y: sy(c.operating.cfm) },
    })),
    vent: {
      d: line(vent),
      label: { x: sx(ventEnd.pressurePa), y: sy(ventEnd.cfm) - 6, label: "What the rear openings pass" },
    },
    xTicks: [0, 5, 10, 15, 20, 25].filter((v) => v <= maxPa).map((v) => ({ x: sx(v), y: box.y + box.h, label: `${v}` })),
    yTicks: Array.from({ length: maxCfm / 100 + 1 }, (_, i) => i * 100).map((v) => ({
      x: box.x + box.w,
      y: sy(v),
      label: `${v}`,
    })),
  };
}

// --- DCI-333: what one spike may reach before the supply trips --------------

export const ENVELOPE_MS: [number, number] = [0.05, 200];
export const ENVELOPE_PERCENT: [number, number] = [60, 260];

export interface EnvelopeChart {
  box: Box;
  tolerance: string;
  cardLimit: string;
  toleranceLabel: Mark;
  cardLabel: Mark;
  intel: Mark[];
  dots: { x: number; y: number; trips: boolean }[];
  xTicks: Mark[];
  yTicks: Mark[];
  // True where the card's ceiling rises above what the supply tolerates.
  crosses: boolean;
}

export function envelopeChart(env: Envelope, box: Box): EnvelopeChart {
  const [msLo, msHi] = ENVELOPE_MS;
  const [pLo, pHi] = ENVELOPE_PERCENT;
  const sx = logarithmic(msLo, msHi, box.x, box.x + box.w);
  const syRaw = linear(pLo, pHi, box.y + box.h, box.y);
  const sy = (v: number) => syRaw(Math.min(pHi, Math.max(pLo, v)));
  const pts = (line: { ms: number; percent: number }[]) =>
    line.map((p) => ({ x: sx(p.ms), y: sy(p.percent) }));
  // The tolerance line runs off the top of the chart for short spikes. Start
  // it where it enters, found on the straight segment between two points.
  const entering = (line: { ms: number; percent: number }[]) => {
    const i = line.findIndex((p) => p.percent <= pHi);
    if (i <= 0) return line;
    const [a, b] = [line[i - 1], line[i]];
    const t = (a.percent - pHi) / (a.percent - b.percent);
    const ms = Math.exp(Math.log(a.ms) + t * (Math.log(b.ms) - Math.log(a.ms)));
    return [{ ms, percent: pHi }, ...line.slice(i)];
  };
  const lastCard = env.cardLimit[env.cardLimit.length - 1];
  const lastTol = env.tolerance[env.tolerance.length - 1];
  const ends = spread([sy(lastTol.percent), sy(lastCard.percent)], 12, box.y + 6, box.y + box.h - 4);
  return {
    box,
    tolerance: path(pts(entering(env.tolerance))),
    cardLimit: path(pts(env.cardLimit)),
    toleranceLabel: { x: box.x + box.w + 6, y: ends[0], label: `Trips above this (${env.oppPercent}%)` },
    cardLabel: { x: box.x + box.w + 6, y: ends[1], label: "Most the card may draw" },
    intel: env.intelRows.map((p) => ({ x: sx(p.ms), y: sy(p.percent), label: `${p.percent}%` })),
    dots: env.spikes
      .filter((s) => s.ms >= msLo && s.ms <= msHi)
      .map((s) => ({ x: r1(sx(s.ms)), y: r1(sy(s.percent)), trips: s.trips })),
    xTicks: [0.1, 1, 10, 100].map((v) => ({ x: sx(v), y: box.y + box.h, label: v < 1 ? `${v * 1000} µs` : `${v} ms` })),
    yTicks: [100, 150, 200, 250].map((v) => ({ x: box.x, y: sy(v), label: `${v}%` })),
    crosses: env.tolerance.some((t, i) => t.percent < env.cardLimit[i].percent),
  };
}

// --- wording ----------------------------------------------------------------

const whole = (n: number) => Math.round(n).toLocaleString("en-US");

// A trip rate in words a reader can weigh: "27 an hour", "1 in 5,600 hours".
export function rateText(perHour: number): string {
  if (!(perHour > 0)) return "none";
  if (perHour >= 10) return `${whole(perHour)} an hour`;
  if (perHour >= 1) return `${perHour.toFixed(1)} an hour`;
  const hours = 1 / perHour;
  if (hours >= 1e7) return "under 1 in 10 million hours";
  const digits = hours < 10 ? hours.toFixed(1) : whole(Number(hours.toPrecision(2)));
  return `1 in ${digits} hours`;
}

// Short form for a grid cell.
export function rateCell(perHour: number): string {
  if (!(perHour > 0)) return "0";
  if (perHour >= 100) return whole(Number(perHour.toPrecision(2)));
  if (perHour >= 1) return perHour.toPrecision(2);
  if (perHour >= 0.01) return perHour.toFixed(2);
  return perHour.toExponential(0).replace("e-", "e\u2212");
}
