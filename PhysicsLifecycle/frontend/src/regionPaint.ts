// What each block of the lifecycle map shows: its fill, its label and the
// figure under the label. Pure, so `npm test` can check that the telecom
// personality paints exactly as it did before DCI-091.
import type { MapRegion, SimState } from "./types";

// Label ink: black or white, whichever contrasts more with the fill under it.
// One of the two always reaches 4.58:1 on any opaque colour, so a label stays
// readable at every point of the activity ramp (DCI-035).
export function inkFor(fill: string): string {
  if (!/^#[0-9a-f]{6}$/i.test(fill)) return "#ffffff";
  const lin = (i: number) => {
    const c = parseInt(fill.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const l = 0.2126 * lin(1) + 0.7152 * lin(3) + 0.0722 * lin(5);
  return (l + 0.05) / 0.05 >= 1.05 / (l + 0.05) ? "#000000" : "#ffffff";
}

// The load ramp (0–100%+): blue idle → green working → yellow busy → red
// saturated; loads past 100% (over-demand) clip into deep red.
const STOPS: [number, string][] = [
  [0.0, "#2c4fd8"],
  [0.35, "#2596be"],
  [0.6, "#7fbf5a"],
  [0.8, "#e8c33d"],
  [0.92, "#e07b28"],
  [1.0, "#c8281e"],
];

function lerpColor(a: string, b: string, f: number): string {
  const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
  const pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  const c = pa.map((v, i) => Math.round(v + (pb[i] - v) * f));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

export function loadColor(pct: number): string {
  const f = Math.max(0, Math.min(1, pct / 100));
  for (let i = 1; i < STOPS.length; i++) {
    if (f <= STOPS[i][0]) {
      const [f0, c0] = STOPS[i - 1];
      const [f1, c1] = STOPS[i];
      return lerpColor(c0, c1, (f - f0) / (f1 - f0));
    }
  }
  return STOPS[STOPS.length - 1][1];
}

/** The panel the ledger bar is drawn on: the map's own dark, one step up. */
export const LEDGER_PANEL = "#141d2b";

export interface RegionPaint {
  fill: string;
  ink: string;
  /** Dashed "SATURATED" outline: only ever a load above 100%. */
  over: boolean;
  label: string;
  /** The line under the label; null draws none. */
  figure: string | null;
}

type PaintState = Pick<SimState, "regionLoad" | "ewasteKg">;

/** Every block as a load: the painting both personalities had before DCI-091. */
export function loadPaint(r: MapRegion, state: PaintState | null): RegionPaint {
  const load = state?.regionLoad[r.id] ?? 0;
  const over = load > 100;
  const fill = loadColor(load);
  return {
    fill,
    ink: inkFor(fill),
    over,
    label: over ? `${r.label} — SATURATED` : r.label,
    figure: r.w >= 20 && r.h >= 7 && state ? `${load.toFixed(0)}%` : null,
  };
}

/**
 * The circular-design personality. Four blocks stop reading as loads:
 * `ledger` is a panel the bar is drawn on, `grid` keeps its ramp colour but
 * reads in kg/kWh, `materials` reads its e-waste in kg, and `device` gives
 * its lower edge to the crisis strip. The rest keep the load painting.
 */
export function circularPaint(
  r: MapRegion,
  state: PaintState | null,
  gridKgPerKwh: number | null,
): RegionPaint {
  const base = loadPaint(r, state);
  switch (r.id) {
    case "ledger":
      return { fill: LEDGER_PANEL, ink: "#ffffff", over: false, label: r.label, figure: null };
    case "grid":
      return {
        ...base,
        over: false,
        label: r.label,
        figure: gridKgPerKwh === null ? null : `${gridKgPerKwh.toFixed(2)} kgCO2e/kWh`,
      };
    case "materials":
      return {
        ...base,
        over: false,
        label: r.label,
        figure: state ? `${state.ewasteKg.toFixed(1)} kg e-waste` : null,
      };
    case "device":
      return { ...base, figure: null };
    default:
      return base;
  }
}
