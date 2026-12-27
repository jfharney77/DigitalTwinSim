// TI-119: the geometry of the temperature-against-hours chart. Pure; every
// temperature comes from GET /api/room.
import type { HeatBuild } from "./types";

// The UA values the slider offers, W/K. static.json repeats them, so each has
// a snapshot on the hosted build.
export const UA_VALUES = [30, 40, 50, 60, 70, 80, 90, 100];

export const PLOT_W = 200;
export const PLOT_H = 96;
export const PLOT = { left: 13, right: 196, top: 6, bottom: 84 };
export const FLOOR_C = 20;

// The axis top: room for the hottest curve, never below 40 so that Dell's
// 35 °C line is always on the chart.
export function ceilingC(builds: Pick<HeatBuild, "tempsC">[]): number {
  const hottest = Math.max(...builds.flatMap((b) => b.tempsC));
  return Math.max(40, Math.ceil((hottest + 2) / 5) * 5);
}

export function xAt(hours: number, lastHour: number): number {
  return PLOT.left + (hours / lastHour) * (PLOT.right - PLOT.left);
}

export function yAt(tempC: number, topC: number): number {
  return PLOT.bottom - ((tempC - FLOOR_C) / (topC - FLOOR_C)) * (PLOT.bottom - PLOT.top);
}

export function linePoints(hours: number[], temps: number[], topC: number): string {
  const last = hours[hours.length - 1];
  return temps
    .map((t, i) => `${xAt(hours[i], last).toFixed(2)},${yAt(t, topC).toFixed(2)}`)
    .join(" ");
}

export function yTicks(topC: number): number[] {
  const step = topC > 60 ? 10 : 5;
  const ticks: number[] = [];
  for (let t = FLOOR_C; t <= topC; t += step) ticks.push(t);
  return ticks;
}

// "after 25 min", "after 1.4 h", or "never".
export function whenText(hours: number | null): string {
  if (hours === null) return "never";
  if (hours === 0) return "at once";
  if (hours < 1) return `after ${Math.round(hours * 60)} min`;
  return `after ${hours.toFixed(1)} h`;
}
