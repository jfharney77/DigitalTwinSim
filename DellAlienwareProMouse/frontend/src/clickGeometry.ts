// Pure drawing helpers for the mouse map: where the marks on the report
// interval sit, how two boxes are joined, and how rates, milliseconds, hours
// and counts are written. No React and no DOM, so `node --test` can run them
// (test/clickGeometry.test.ts). Nothing here computes a figure the engine
// owns: the helpers place and format numbers the backend sent.

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

// The interval region is one report interval drawn to scale: its left edge
// is the report that just left and its right edge is the next one. The
// ruler is inset so the two report ticks and their labels stay inside.
export const RULER_INSET = 4;

export function rulerSpan(box: Box): { x0: number; x1: number; y: number } {
  return { x0: box.x + RULER_INSET, x1: box.x + box.w - RULER_INSET, y: box.y + box.h * 0.62 };
}

// Where a wait of `waitMs` before the next report starts on the ruler: the
// worst case starts at the left edge, the average halfway, no wait at the
// right edge. Clamped, so a bad number cannot leave the box.
export function waitStartX(box: Box, waitMs: number, intervalMs: number): number {
  const { x0, x1 } = rulerSpan(box);
  const share = intervalMs > 0 ? Math.max(0, Math.min(1, waitMs / intervalMs)) : 0;
  return x1 - share * (x1 - x0);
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

// A report rate: "125 Hz", "1 kHz", "4 kHz".
export function formatRate(hz: number): string {
  return hz >= 1000 && hz % 1000 === 0 ? `${hz / 1000} kHz` : `${hz} Hz`;
}

// Milliseconds with no trailing zeros: "0.125 ms", "0.0625 ms", "4 ms".
export function formatMs(ms: number): string {
  const v = Math.abs(ms) < 5e-7 ? 0 : ms;
  return `${Number(v.toFixed(4))} ms`;
}

// Hours on a charge. Dell's figures are whole; an estimate says "about".
export function formatHours(h: number, estimated: boolean): string {
  const n = Math.round(h).toLocaleString("en-US");
  return estimated ? `about ${n} h` : `${n} h`;
}

// A drain relative to 1 kHz: "3.75x", "0.20x".
export function formatDrain(x: number): string {
  return `${x.toFixed(2)}x`;
}

// Counts in one report: whole numbers with separators.
export function formatCounts(n: number): string {
  return Math.round(n).toLocaleString("en-US");
}

// The hero figure arrives in ms per hour; it reads better in microseconds.
export function formatBought(msPerHour: number): string {
  if (msPerHour === 0) return "nothing traded";
  return `${(msPerHour * 1000).toFixed(2)} µs per hour`;
}

// Find the motion row for a resolution and a hand speed. Null when the
// engine sent no such row, so the caller shows a dash, not a guess.
export function pickMotion<T extends { dpi: number; speedIps: number }>(
  rows: readonly T[],
  dpi: number,
  speedIps: number,
): T | null {
  return rows.find((r) => r.dpi === dpi && r.speedIps === speedIps) ?? null;
}

// The distinct values of one column, in the order the engine sent them.
export function distinct(values: readonly number[]): number[] {
  return values.filter((v, i) => values.indexOf(v) === i);
}
