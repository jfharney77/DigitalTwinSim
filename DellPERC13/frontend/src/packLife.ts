// DCI-363: the arithmetic behind the pack-life chart and tables on the
// use-case page. Pure: the numbers come from GET /api/pack-life and nothing
// here computes a life. Tested by test/packLife.test.ts.
import type { PackLifeRow } from "./types";

export interface ChartBox {
  width: number;
  height: number;
  left: number;
  right: number;
  top: number;
  bottom: number;
}

export const CHART_BOX: ChartBox = {
  width: 560,
  height: 274,
  left: 52,
  right: 26,
  top: 28,
  bottom: 38,
};

// Years are drawn on a log axis: every policy's life is the same curve
// scaled by a temperature factor, so the lines come out straight and
// parallel, and 2.5 years is as readable as 25.
export const YEAR_TICKS = [2, 5, 10, 20, 30];

export function policiesOf(rows: PackLifeRow[]): string[] {
  const seen: string[] = [];
  for (const r of rows) if (!seen.includes(r.policy)) seen.push(r.policy);
  return seen;
}

export function tempsOf(rows: PackLifeRow[]): number[] {
  const seen: number[] = [];
  for (const r of rows) if (!seen.includes(r.packC)) seen.push(r.packC);
  return seen.sort((a, b) => a - b);
}

export function cell(rows: PackLifeRow[], policy: string, packC: number): PackLifeRow | null {
  return rows.find((r) => r.policy === policy && r.packC === packC) ?? null;
}

export function xOf(packC: number, temps: number[], box: ChartBox = CHART_BOX): number {
  const lo = temps[0];
  const hi = temps[temps.length - 1];
  const span = box.width - box.left - box.right;
  return hi === lo ? box.left + span / 2 : box.left + (span * (packC - lo)) / (hi - lo);
}

export function yOf(years: number, box: ChartBox = CHART_BOX): number {
  const lo = Math.log(YEAR_TICKS[0]);
  const hi = Math.log(YEAR_TICKS[YEAR_TICKS.length - 1]);
  const clamped = Math.min(Math.max(Math.log(Math.max(years, 1e-9)), lo), hi);
  const span = box.height - box.top - box.bottom;
  return box.top + span * (1 - (clamped - lo) / (hi - lo));
}

export interface SeriesPoint {
  x: number;
  y: number;
  row: PackLifeRow;
}

export function seriesPoints(
  rows: PackLifeRow[],
  policy: string,
  box: ChartBox = CHART_BOX,
): SeriesPoint[] {
  const temps = tempsOf(rows);
  return temps
    .map((t) => cell(rows, policy, t))
    .filter((r): r is PackLifeRow => r !== null)
    .map((row) => ({ x: xOf(row.packC, temps, box), y: yOf(row.yearsOfWriteBack, box), row }));
}

export function polyline(points: SeriesPoint[]): string {
  return points.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
}

// A life still running at the end of the calendar is a floor, not a figure.
export function formatYears(row: PackLifeRow): string {
  return row.beyondHorizon ? `${Math.floor(row.yearsOfWriteBack + 0.005)}+` : years2(row.yearsOfWriteBack);
}

// The backend serves lives to two decimals. Print exactly that: rounding a
// rounded figure again turns 14.15 (from 14.146) into 14.2.
export function years2(years: number): string {
  return years.toFixed(2);
}

export function learnPeriod(days: number): string {
  if (days === 1) return "every 24 hours";
  return `every ${days} days`;
}

// How many times longer just-enough keeps write-back than full charge.
export function gain(rows: PackLifeRow[], packC: number, full: string): number | null {
  const a = cell(rows, "just-enough", packC);
  const b = cell(rows, full, packC);
  if (!a || !b || b.yearsOfWriteBack <= 0 || a.beyondHorizon || b.beyondHorizon) return null;
  return a.yearsOfWriteBack / b.yearsOfWriteBack;
}

// One sentence a screen reader gets instead of the lines.
export function describeChart(rows: PackLifeRow[]): string {
  const temps = tempsOf(rows);
  if (temps.length === 0) return "No pack-life figures.";
  const lo = temps[0];
  const hi = temps[temps.length - 1];
  const parts = policiesOf(rows).map((p) => {
    const a = cell(rows, p, lo);
    const b = cell(rows, p, hi);
    if (!a || !b) return "";
    return `${a.policyLabel}: ${formatYears(a)} years at ${lo} °C, ${formatYears(b)} at ${hi} °C`;
  });
  return (
    `Years of write-back against pack temperature, ${lo} to ${hi} °C, on a log scale. ` +
    parts.filter(Boolean).join(". ") +
    ". Estimates."
  );
}

// Each policy gets a slot: a palette colour and a dash, so colour is never
// the only thing telling two lines apart.
export const SERIES_DASH = ["", "7 4", "2 4", "10 3 2 3"];
export function seriesSlot(index: number): number {
  return index % SERIES_DASH.length;
}
