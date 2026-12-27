// Pure drawing helpers for the keyboard map: where the cell's level sits,
// how two boxes are joined, and how joules, days and seconds are written.
// No React and no DOM, so `node --test` can run them (test/cellGeometry.test.ts).

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

// The cell is drawn as two stacked boxes on one voltage scale: `top` spans
// the cut-off up to full, `floor` spans zero up to the cut-off. The level is
// measured from the bottom of `floor`.
export function levelY(v: number, vMax: number, top: Box, floor: Box): number {
  const bottom = floor.y + floor.h;
  const height = top.h + floor.h;
  const share = Math.max(0, Math.min(1, vMax > 0 ? v / vMax : 0));
  return bottom - share * height;
}

// The filled part of the cell, split at the cut-off line so each band can be
// drawn in its own colour: `usable` is above the line, `below` under it.
export function levelBands(
  v: number,
  vMax: number,
  top: Box,
  floor: Box,
): { usable: { y: number; h: number }; below: { y: number; h: number } } {
  const y = levelY(v, vMax, top, floor);
  const line = floor.y;
  const bottom = floor.y + floor.h;
  return {
    usable: { y: Math.min(y, line), h: Math.max(0, line - y) },
    below: { y: Math.max(y, line), h: Math.max(0, bottom - Math.max(y, line)) },
  };
}

// Join two boxes with one straight line, drawn from `a` to `b`. Side by side:
// edge to edge at a height both boxes share where they can. Stacked: from the
// facing edge of one to the facing edge of the other.
export function joinBoxes(a: Box, b: Box): { x1: number; y1: number; x2: number; y2: number } {
  const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
  const apart = a.x + a.w <= b.x || b.x + b.w <= a.x;
  if (apart) {
    const aLeft = a.x <= b.x;
    const ya = clamp(b.y + b.h / 2, a.y + 0.8, a.y + a.h - 0.8);
    const yb = clamp(a.y + a.h / 2, b.y + 0.8, b.y + b.h - 0.8);
    return aLeft
      ? { x1: a.x + a.w, y1: ya, x2: b.x, y2: yb }
      : { x1: a.x, y1: ya, x2: b.x + b.w, y2: yb };
  }
  const lo = Math.max(a.x, b.x);
  const hi = Math.min(a.x + a.w, b.x + b.w);
  const x = (lo + hi) / 2;
  return a.y <= b.y
    ? { x1: x, y1: a.y + a.h, x2: x, y2: b.y }
    : { x1: x, y1: a.y, x2: x, y2: b.y + b.h };
}

// Joules: one decimal under 100, whole numbers above, never "-0".
export function formatJoules(j: number): string {
  const v = Math.abs(j) < 0.05 ? 0 : j;
  if (v === 0) return "0 J";
  return v < 100 ? `${v.toFixed(1)} J` : `${Math.round(v).toLocaleString("en-US")} J`;
}

export function formatVolts(v: number): string {
  return `${v.toFixed(2)} V`;
}

// Days of typing left: "90 days", "2.5 days", "none".
export function formatDays(d: number): string {
  if (d < 0.05) return "none";
  if (d < 10) return `${d.toFixed(1)} days`;
  return `${Math.round(d)} days`;
}

// A length of time on the charger: "5 s", "64 s", "3.7 min".
export function formatSeconds(s: number): string {
  if (s < 0.5) return "0 s";
  if (s < 100) return `${Math.round(s)} s`;
  return `${(s / 60).toFixed(1)} min`;
}

// The trace's own clock, in days since the first full charge.
export function formatDay(day: number): string {
  if (day < 0.0005) return "day 0";
  return `day ${day < 100 && Math.abs(day - Math.round(day)) > 0.01 ? day.toFixed(1) : Math.round(day)}`;
}
