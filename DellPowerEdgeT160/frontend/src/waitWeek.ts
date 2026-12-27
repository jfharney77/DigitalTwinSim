// DCI-368. Geometry for the week's wait chart: pure, so `npm test` can check
// it. The backend sends the wait for a fault at the start of each hour of the
// week; inside an hour the wait falls by an hour (or stays at zero), and at a
// cut-off it jumps, which is the sawtooth.

export interface Pt {
  x: number;
  y: number;
}

export const WEEK_HOURS = 168;

/** Two points an hour: the wait at the hour's start and just before its end. */
export function sawtooth(waits: number[], width: number, height: number, maxHours: number): Pt[] {
  if (waits.length === 0 || maxHours <= 0) return [];
  const x = (h: number) => (h / waits.length) * width;
  const y = (w: number) => height - (Math.min(Math.max(w, 0), maxHours) / maxHours) * height;
  return waits.flatMap((w, h) => [
    { x: x(h), y: y(w) },
    { x: x(h + 1), y: y(Math.max(0, w - 1)) },
  ]);
}

export function toPath(points: Pt[]): string {
  return points
    .map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(2)} ${p.y.toFixed(2)}`)
    .join(" ");
}

/** The y of a horizontal line at `hours`, on the same scale. */
export function levelY(hours: number, height: number, maxHours: number): number {
  return height - (hours / maxHours) * height;
}

/** A round axis top at or above the longest wait. */
export function axisTop(waits: number[], step = 24): number {
  const longest = Math.max(0, ...waits);
  return Math.max(step, Math.ceil(longest / step) * step);
}

/** Hours of the week whose fault waits no longer than `hours`. */
export function hoursWithin(waits: number[], hours: number): number[] {
  return waits.flatMap((w, h) => (w <= hours ? [h] : []));
}
