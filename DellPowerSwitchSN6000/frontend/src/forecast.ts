// Pure helpers for the margin forecast panel (DCI-033). No DOM, no fetch.
import type { ForecastDay } from "./types";

export const CHART_W = 220;
export const CHART_H = 140;
// The margin axis: from the trace's gray margin to just over the healthy one.
export const Y_MIN_DB = -1.5;
export const Y_MAX_DB = 2.0;

export function xDay(day: number, lastDay: number, w = CHART_W): number {
  return lastDay <= 0 ? 0 : (day / lastDay) * w;
}

export function yMargin(db: number, h = CHART_H): number {
  const clamped = Math.min(Y_MAX_DB, Math.max(Y_MIN_DB, db));
  return ((Y_MAX_DB - clamped) / (Y_MAX_DB - Y_MIN_DB)) * h;
}

export function marginPoints(days: ForecastDay[], w = CHART_W, h = CHART_H): string {
  const last = days.length ? days[days.length - 1].day : 0;
  return days.map((d) => `${round1(xDay(d.day, last, w))},${round1(yMargin(d.marginDb, h))}`).join(" ");
}

function round1(x: number): number {
  return Math.round(x * 10) / 10;
}

export function dbLabel(db: number): string {
  const s = db.toFixed(2);
  return db > 0 ? `+${s} dB` : `${s.replace("-", "−")} dB`;
}

export function daysLabel(d: number | null): string {
  if (d === null) return "not falling";
  if (d === 0) return "now";
  if (d > 365) return "over a year";
  return `${d.toFixed(1)} days`;
}

export function rateLabel(perSec: number): string {
  if (perSec >= 1e6) return `${(perSec / 1e6).toFixed(1)} million/s`;
  return `${Math.round(perSec).toLocaleString("en-US")}/s`;
}

// The first day the forecast says watch, or null.
export function firstWatch(days: ForecastDay[]): ForecastDay | null {
  return days.find((d) => d.state !== "healthy") ?? null;
}

// Every day on which the counters an alarm reads are all zero.
export function allGreen(days: ForecastDay[]): boolean {
  return days.every((d) => d.uncorrectablePerSec === 0 && d.retransmitsPerSec === 0);
}

export function berLabel(ber: number): string {
  const [m, e] = ber.toExponential(2).split("e");
  return `${m}e${e.replace("+", "").replace("-", "−")}`;
}
