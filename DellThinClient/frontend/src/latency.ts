// DCI-289: the three lines of arithmetic behind the "Where can the desktop
// live?" panel, so its sliders need no round trip. The same sums are in
// backend/app/latency.py; test/latency.test.ts holds this file to the
// backend's served table.

export interface LatencySettings {
  partsMs: number[]; // input, render, encode, decode
  fps: number;
  routeFactor: number;
  fibreMsPerKm: number; // one way
}

// Half a frame period: the average wait for the next captured frame.
export const frameWaitMs = (fps: number): number => 500 / fps;

export const fixedMs = (s: LatencySettings): number =>
  s.partsMs.reduce((a, b) => a + b, 0) + frameWaitMs(s.fps);

export const networkMs = (km: number, s: LatencySettings): number =>
  2 * s.routeFactor * km * s.fibreMsPerKm;

export const rttMs = (km: number, s: LatencySettings): number => fixedMs(s) + networkMs(km, s);

// Map distance a budget reaches; zero when the fixed work already spends it.
export const reachKm = (budgetMs: number, jitterMs: number, s: LatencySettings): number =>
  Math.max(0, budgetMs - fixedMs(s) - jitterMs) / (2 * s.fibreMsPerKm * s.routeFactor);

// Rows for labels drawn to the right of their marks: the rightmost mark takes
// the row nearest the axis and each mark to its left the next row up, so no
// mark's line can pass through another mark's label.
export function stackRows(xs: number[]): number[] {
  const rows = new Array<number>(xs.length).fill(0);
  xs.map((x, i) => [x, i] as const)
    .sort((a, b) => b[0] - a[0] || a[1] - b[1])
    .forEach(([, i], row) => {
      rows[i] = row;
    });
  return rows;
}

export const km = (v: number): string =>
  `${(v > 0 && v < 5 ? Math.round(v) : Math.round(v / 10) * 10).toLocaleString("en-US")} km`;
