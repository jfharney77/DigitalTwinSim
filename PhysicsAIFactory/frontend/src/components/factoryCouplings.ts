import type { SimState } from "../types";

// The arithmetic behind FactoryView's drawing, kept free of React and the DOM
// so it can be tested with `node --test` (frontend/test/). Every number here
// is read from one SimState: nothing is a frontend constant.

// --- Paint ------------------------------------------------------------------

// Activity ramp: idle slate, Dell blue, green as a block gets busier. Busy is
// not a fault, so the ramp never reaches red. Red is reserved for the blocks
// the engine names in limitingRegions.
export const STOPS: [number, string][] = [
  [0.0, "#233043"],
  [0.5, "#2596be"],
  [1.0, "#5fae4e"],
];
export const LIMITING = "#c8281e";

// Block labels and stats sit on a translucent plate, so their contrast does
// not depend on how busy the block under them is.
export const LABEL_COLOR = "#e8eef7";
export const STAT_COLOR = "#dce6f2";
export const PLATE_RGB: [number, number, number] = [13, 20, 32];
export const PLATE_ALPHA = 0.72;
export const PLATE = `rgba(${PLATE_RGB.join(", ")}, ${PLATE_ALPHA})`;

function hexRgb(hex: string): [number, number, number] {
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number];
}

export function lerpColor(a: string, b: string, f: number): string {
  const pa = hexRgb(a);
  const pb = hexRgb(b);
  const c = pa.map((v, i) => Math.round(v + (pb[i] - v) * f));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

export function statusColor(v: number): string {
  const f = Math.max(0, Math.min(1, v / 100));
  for (let i = 1; i < STOPS.length; i++) {
    if (f <= STOPS[i][0]) {
      const [f0, c0] = STOPS[i - 1];
      const [f1, c1] = STOPS[i];
      return lerpColor(c0, c1, (f - f0) / (f1 - f0));
    }
  }
  return STOPS[STOPS.length - 1][1];
}

// WCAG 2 relative luminance and contrast ratio.
function luminance([r, g, b]: [number, number, number]): number {
  const lin = (v: number) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

export function contrast(a: [number, number, number], b: [number, number, number]): number {
  const la = luminance(a);
  const lb = luminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

/** The colour a reader sees behind a label: the plate composited on a fill. */
export function plateOver(fillHex: string): [number, number, number] {
  const fill = hexRgb(fillHex);
  return PLATE_RGB.map((p, i) => PLATE_ALPHA * p + (1 - PLATE_ALPHA) * fill[i]) as [
    number, number, number,
  ];
}

/** Contrast of a text colour against the plate drawn over a block fill. */
export function contrastOnPlate(textHex: string, fillHex: string): number {
  return contrast(hexRgb(textHex), plateOver(fillHex));
}

/** Contrast of a text colour directly on a fill (what the view did before). */
export function contrastOnFill(textHex: string, fillHex: string): number {
  return contrast(hexRgb(textHex), hexRgb(fillHex));
}

/** Width of a text run in user units, estimated without measuring the DOM.
 *  The diagram's labels are monospace, about 0.6 em per character. */
export function textWidth(text: string, fontSize: number, letterSpacing = 0): number {
  return text.length * (fontSize * 0.6 + letterSpacing);
}

// --- Couplings: what crosses each line between two blocks ---------------------

export type CouplingId = "data" | "fabric" | "power" | "cooling";

export interface Coupling {
  id: CouplingId;
  /** What is needed or allowed, in `unit`. */
  track: number;
  /** What is delivered or used, in `unit`. */
  fill: number;
  unit: string;
  /** clamp(fill / track, 0, 1); 0 when nothing crosses the line yet. */
  f: number;
  /** 1 - f while the line carries anything, else 0. */
  short: number;
  /** False before the line carries anything (no demand, no power drawn). */
  active: boolean;
  /** The unfilled part is a shortfall that costs GPU time (drawn hatched). */
  starved: boolean;
  /** The line is at its limit and the engine is shedding load because of it. */
  atWall: boolean;
  /** One short number for the gauge's midpoint. */
  label: string;
  /** The full sentence, for the accessible name and the tooltip. */
  aria: string;
}

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const pct = (f: number) => `${Math.round(f * 100)}%`;

function record(
  id: CouplingId, track: number, fill: number, unit: string, active: boolean,
): Pick<Coupling, "id" | "track" | "fill" | "unit" | "f" | "short" | "active"> {
  const f = active && track > 0 ? clamp01(fill / track) : 0;
  return { id, track, fill, unit, f, short: active ? 1 - f : 0, active };
}

/** The four coupling gauges for one sim hour. At reading levels 1 and 2 the
 *  labels are spelled out, as the block stats are. */
export function couplings(s: SimState, level: number): Coupling[] {
  const plain = level <= 2;

  // data -> compute: storage supply against the cluster's demand.
  const d = record("data", s.storageDemandGbps, s.storageSupplyGbps, "GB/s", s.storageDemandGbps > 0);
  const starved = d.active && s.storageSupplyGbps < s.storageDemandGbps;
  const idle = `${s.gpuIdleDataPct.toFixed(0)}%`;
  const data: Coupling = {
    ...d,
    starved,
    atWall: false,
    label: !d.active
      ? (plain ? "nothing to feed yet" : "no demand yet")
      : starved
        ? (plain ? `data for ${pct(d.f)} of the work, ${idle} waits` : `${pct(d.f)} fed · ${idle} idle`)
        : (plain ? "all the data arrives" : "100% fed"),
    aria: !d.active
      ? "Data to compute: no GPU is asking for data yet."
      : `Data to compute: storage supplies ${s.storageSupplyGbps.toFixed(0)} of the ` +
        `${s.storageDemandGbps.toFixed(0)} GB/s the GPUs ask for` +
        (starved ? `, so ${s.gpuIdleDataPct.toFixed(1)}% of GPU time is idle waiting for data.` : "."),
  };

  // fabric <-> compute: the share of each training step the network keeps.
  const fb = record("fabric", 100, s.fabricEffPct, "%", s.phase === "train");
  const tax = `${(100 - s.fabricEffPct).toFixed(0)}%`;
  const fabric: Coupling = {
    ...fb,
    starved: false,
    atWall: false,
    label: !fb.active
      ? (plain ? "no training yet" : "idle")
      : (plain ? `network costs ${tax}` : `${tax} comms tax`),
    aria: !fb.active
      ? "Fabric and compute: no training traffic yet."
      : `Fabric and compute: the network keeps ${s.fabricEffPct.toFixed(0)}% of every ` +
        `training step; the other ${tax} is the communication tax.`,
  };

  // power -> compute: facility draw against the budget.
  const p = record("power", s.mwBudget, s.facilityMw, "MW", s.facilityMw > 0);
  // The cap acts through the clock unless the build asked for the linear
  // cut, in which case the clock stays at full and is not mentioned.
  const clocked = s.powerCapped && s.clockFraction < 1;
  const clockPct = `${(s.clockFraction * 100).toFixed(0)}%`;
  const clock = clocked ? `, clock ${clockPct}` : "";
  const power: Coupling = {
    ...p,
    starved: false,
    atWall: s.powerCapped,
    label: s.powerCapped
      ? (plain ? "at the power limit" : "at the wall") + clock
      : (plain ? `${pct(p.f)} of the power limit` : `${pct(p.f)} of budget`),
    aria:
      `Power to compute: the facility draws ${s.facilityMw.toFixed(2)} of its ` +
      `${s.mwBudget.toFixed(2)} MW budget` +
      (!s.powerCapped
        ? "."
        : clocked
          ? `; it is at the wall and GPU clocks are capped at ${clockPct} of full.`
          : "; it is at the wall and GPU utilization is cut to fit."),
  };

  // cooling -> compute: the IT share of facility power, which is 1 / PUE.
  const itShare = s.pue > 0 ? s.facilityMw / s.pue : 0;
  const c = record("cooling", s.facilityMw, itShare, "MW", s.facilityMw > 0);
  const cooling: Coupling = {
    ...c,
    starved: false,
    atWall: false,
    label: !c.active
      ? (plain ? "nothing to cool yet" : "no load")
      : (plain ? `${pct(c.f)} reaches the computers` : `1/PUE ${pct(c.f)} to IT`),
    aria: !c.active
      ? "Cooling and compute: nothing is drawing power yet."
      : `Cooling and compute: at PUE ${s.pue.toFixed(2)}, ${pct(c.f)} of facility power ` +
        `reaches the IT equipment (1 / PUE); the other ${pct(c.short)} runs cooling ` +
        "and building overhead. This is a share of power, not cooling capacity.",
  };

  return [data, fabric, power, cooling];
}

// --- Gauge geometry -----------------------------------------------------------

export interface Bar {
  x: number;
  y: number;
  length: number;
  thickness: number;
  /** The end the fill grows from. */
  from: "left" | "right";
}

export interface GaugeRects {
  track: { x: number; y: number; width: number; height: number };
  fill: { x: number; y: number; width: number; height: number };
  /** The unfilled remainder (hatched when the coupling is starved). */
  rest: { x: number; y: number; width: number; height: number };
  /** x of the full-scale end, where the cap glyph is drawn. */
  capX: number;
}

/** Where a coupling's bar is drawn. Thickness is fixed: the ratio is the
 *  message, so nothing rescales when the scenario changes size. */
export function gaugeRects(c: Coupling, bar: Bar): GaugeRects {
  const filled = bar.length * c.f;
  const base = { y: bar.y, height: bar.thickness };
  const left = bar.from === "left";
  return {
    track: { x: bar.x, width: bar.length, ...base },
    fill: { x: left ? bar.x : bar.x + bar.length - filled, width: filled, ...base },
    rest: { x: left ? bar.x + filled : bar.x, width: bar.length - filled, ...base },
    capX: left ? bar.x + bar.length : bar.x,
  };
}

// --- Rack grid: lit, down, not yet installed -----------------------------------

export interface RackSplit {
  /** Racks drawn at the utilization tint. */
  lit: number;
  /** Installed racks drawn outlined: their GPUs are offline. */
  down: number;
  /** Cells not yet installed. */
  empty: number;
  /** Exact GPU counts, for the tooltip: rounding to racks can hide one GPU. */
  gpusOnline: number;
  gpusDown: number;
}

/** Of `racks` cells: installed ones first, the down ones at the end of the
 *  installed run, so the same trace always draws the same picture. */
export function rackSplit(s: SimState | null, racks: number, gpusPerRack: number): RackSplit {
  if (!s) return { lit: 0, down: 0, empty: racks, gpusOnline: 0, gpusDown: 0 };
  const per = Math.max(1, gpusPerRack);
  const installed = Math.min(racks, Math.round(s.gpusInstalled / per));
  const gpusDown = Math.max(0, s.gpusInstalled - s.gpusOnline);
  const down = Math.min(installed, Math.round(gpusDown / per));
  return {
    lit: installed - down,
    down,
    empty: racks - installed,
    gpusOnline: s.gpusOnline,
    gpusDown,
  };
}

export type RackCell = "lit" | "down" | "empty";

export function rackCells(split: RackSplit): RackCell[] {
  return [
    ...Array<RackCell>(split.lit).fill("lit"),
    ...Array<RackCell>(split.down).fill("down"),
    ...Array<RackCell>(split.empty).fill("empty"),
  ];
}

/** The rack sentence under the map: the text form of the grid. */
export function rackSentence(split: RackSplit): string {
  const total = split.gpusOnline + split.gpusDown;
  if (total === 0) return "No rack is installed yet.";
  const racks = `${split.lit} rack${split.lit === 1 ? "" : "s"} running, ${split.down} down`;
  return `${racks} (${split.gpusOnline.toLocaleString("en-US")} of ${total.toLocaleString("en-US")} installed GPUs online).`;
}
