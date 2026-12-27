// The arithmetic behind two drawings: the bar in each DIMM slot, and the chart
// of bandwidth ceiling against capacity. No numbers of its own: the points
// come from GET /api/contrast.
import type { Contrast, CurveLine, CurvePoint } from "./types";

export interface Fitted {
  dimms: number;
  dimmGb: number;
}

const SMALLEST_GB = 16;
const LARGEST_GB = 256;

/** How long the bar for a module is, from 0.2 at 16 GB to 1 at 256 GB: one
 *  equal step for each doubling. */
export function barFrac(gb: number): number {
  if (gb <= 0) return 0;
  const doublings = Math.log2(LARGEST_GB / SMALLEST_GB);
  return (1 + Math.log2(gb / SMALLEST_GB)) / (1 + doublings);
}

/** What sits in a DIMM slot, or null for a region that is not one. Slots fill
 *  in order from A1. */
export function fittedIn(regionId: string, fitted?: Fitted): { gb: number; frac: number; text: string } | null {
  const m = regionId.match(/^dimm-(\d+)$/);
  if (!m || !fitted) return null;
  const gb = Number(m[1]) <= fitted.dimms ? fitted.dimmGb : 0;
  return { gb, frac: barFrac(gb), text: gb ? `${gb} GB` : "empty" };
}

/** Capacities run from 192 GB to 6 TB, so the axis is one step per doubling. */
export function xFrac(gb: number, range: [number, number]): number {
  return Math.log2(gb / range[0]) / Math.log2(range[1] / range[0]);
}

export function yFrac(gbs: number, range: [number, number]): number {
  return (gbs - range[0]) / (range[1] - range[0]);
}

export function capacityRange(lines: CurveLine[]): [number, number] {
  const all = lines.flatMap((l) => l.points.map((p) => p.capacityGb));
  return [Math.min(...all), Math.max(...all)];
}

/** One tick for each doubling between the two ends. */
export function capacityTicks(range: [number, number]): number[] {
  const out: number[] = [];
  for (let gb = range[0]; gb <= range[1]; gb *= 2) out.push(gb);
  return out;
}

export function capacityText(gb: number): string {
  return gb >= 3072 && gb % 1024 === 0 ? `${gb / 1024} TB` : `${gb.toLocaleString("en-US")} GB`;
}

/** Every way to reach one capacity with a full board, fastest first. */
export function waysTo(gb: number, lines: CurveLine[]): { line: CurveLine; point: CurvePoint }[] {
  return lines
    .flatMap((line) => line.points.filter((p) => p.capacityGb === gb).map((point) => ({ line, point })))
    .sort((a, b) => b.point.ceilingGbs - a.point.ceilingGbs);
}

/** The chart in words, for its accessible name. */
export function curveSummary(c: Contrast): string {
  return c.lines
    .map((l) => {
      const ys = l.points.map((p) => p.ceilingGbs);
      const lo = Math.min(...ys);
      const hi = Math.max(...ys);
      const caps = l.points.map((p) => p.capacityGb);
      const span = `${capacityText(Math.min(...caps))} to ${capacityText(Math.max(...caps))}`;
      return `${l.machine}, ${l.how}: ${lo === hi ? `${lo}` : `${lo} to ${hi}`} GB/s from ${span}.`;
    })
    .join(" ");
}
