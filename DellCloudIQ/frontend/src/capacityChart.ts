// Drawing helpers for the fan chart (DCI-183). Pure; every value is the
// backend's, this only places it.
import type { CapacityDay, CapacityResponse } from "./types";

export const CHART = { width: 1000, height: 360 };

export interface Scales {
  x: (day: number) => number;
  y: (value: number) => number;
  lastDay: number;
  top: number;
}

// The late case runs to thousands of days early on; the axis stops at a round
// number above the middle forecast so the decision end stays readable.
export function scales(data: Pick<CapacityResponse, "days" | "fillDay">): Scales {
  const peak = Math.max(data.fillDay, ...data.days.map((d) => d.p50 ?? 0));
  const top = Math.min(800, Math.ceil(peak / 200) * 200 + 200);
  const lastDay = Math.max(1, data.fillDay);
  return {
    lastDay,
    top,
    x: (day) => (day / lastDay) * CHART.width,
    y: (value) => CHART.height - (Math.min(Math.max(value, 0), top) / top) * CHART.height,
  };
}

type Point = { day: number; value: number | null };

const at = (s: Scales, day: number, value: number) =>
  `${s.x(day).toFixed(1)},${s.y(value).toFixed(1)}`;

/** A polyline as a path; a missing value lifts the pen. */
export function linePath(points: Point[], s: Scales): string {
  let pen = false;
  let out = "";
  for (const p of points) {
    if (p.value === null) {
      pen = false;
      continue;
    }
    out += `${pen ? "L" : "M"}${at(s, p.day, p.value)}`;
    pen = true;
  }
  return out;
}

/** The p10 to p90 band. A late case past the horizon is drawn to the top. */
export function bandPaths(days: CapacityDay[], s: Scales): string[] {
  const shown = days.filter((d) => d.p10 !== null);
  if (shown.length === 0) return [];
  const upper = shown.map((d) => at(s, d.day, d.p90 ?? s.top));
  const lower = shown.map((d) => at(s, d.day, d.p10 as number)).reverse();
  return [`M${upper.join("L")}L${lower.join("L")}Z`];
}

export function yTicks(s: Scales): { value: number; pct: number }[] {
  const step = s.top > 600 ? 200 : 100;
  const out = [];
  for (let value = 0; value <= s.top; value += step)
    out.push({ value, pct: (1 - value / s.top) * 100 });
  return out;
}

export function xTicks(data: Pick<CapacityResponse, "fillDay">): { value: number; pct: number }[] {
  const out = [];
  for (let value = 0; value <= data.fillDay - 20; value += 50)
    out.push({ value, pct: (value / data.fillDay) * 100 });
  return out;
}
