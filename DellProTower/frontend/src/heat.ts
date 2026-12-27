// Geometry for the supply-heat chart: heat left in each supply against DC
// load. Pure, so it is tested without a browser (test/heat.test.ts).
import type { CurvePoint } from "./types";

export interface Box {
  w: number;
  h: number;
  left: number;
  right: number;
  top: number;
  bottom: number;
}

export const HEAT_BOX: Box = { w: 520, h: 220, left: 44, right: 12, top: 12, bottom: 34 };

export interface Scale {
  x: (dcWatts: number) => number;
  y: (heatWatts: number) => number;
  maxDc: number;
  maxHeat: number;
}

// Round a maximum up to a tick the axis can be labelled with.
export function niceMax(value: number, step: number): number {
  return Math.max(step, Math.ceil(value / step) * step);
}

export function heatScale(points: CurvePoint[], box: Box = HEAT_BOX): Scale {
  const maxDc = niceMax(Math.max(0, ...points.map((p) => p.dcWatts)), 60);
  const maxHeat = niceMax(
    Math.max(0, ...points.map((p) => Math.max(p.smallHeatWatts ?? 0, p.largeHeatWatts))),
    10,
  );
  const innerW = box.w - box.left - box.right;
  const innerH = box.h - box.top - box.bottom;
  return {
    x: (dc) => box.left + (Math.max(0, Math.min(maxDc, dc)) / maxDc) * innerW,
    y: (heat) => box.top + innerH - (Math.max(0, Math.min(maxHeat, heat)) / maxHeat) * innerH,
    maxDc,
    maxHeat,
  };
}

// An SVG path through one supply's points; the small supply's line stops
// where it can carry no more.
export function heatPath(points: CurvePoint[], which: "small" | "large", scale: Scale): string {
  const out: string[] = [];
  for (const p of points) {
    const heat = which === "small" ? p.smallHeatWatts : p.largeHeatWatts;
    if (heat === null) continue;
    out.push(`${out.length ? "L" : "M"}${scale.x(p.dcWatts).toFixed(1)} ${scale.y(heat).toFixed(1)}`);
  }
  return out.join(" ");
}

export function ticks(max: number, step: number): number[] {
  const out: number[] = [];
  for (let v = 0; v <= max; v += step) out.push(v);
  return out;
}

// The sentence under the chart, and the chart's accessible description.
export function heatSentence(
  dcWatts: number,
  ordered: { name: string; heat: number },
  other: { name: string; heat: number | null },
): string {
  if (dcWatts <= 0) return "Nothing is drawing power at this step.";
  const w = (n: number) => `${Number(n.toFixed(1))} W`;
  if (other.heat === null) {
    return `At ${w(dcWatts)} of DC load the ${ordered.name} supply keeps ${w(ordered.heat)} as heat; the ${other.name} supply cannot carry this load.`;
  }
  const gap = Math.abs(ordered.heat - other.heat);
  const word = other.heat < ordered.heat ? "less" : "more";
  return `At ${w(dcWatts)} of DC load the ${ordered.name} supply keeps ${w(ordered.heat)} as heat and the ${other.name} supply would keep ${w(other.heat)}, ${w(gap)} ${word}.`;
}
