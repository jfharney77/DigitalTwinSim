// DCI-071: what the dust costs, as arithmetic the chassis view draws.
// React-free and deterministic, so it runs under `npm test` (node --test).
//
// The watts here are the engine's (`fanPowerW`, `fanPowerCleanW`). Its airflow
// model is linear in rpm with a resistance penalty, not a fan curve meeting a
// system curve, so "what the dust adds" is the twin's figure, not a measured one.

export const MAX_GRAIN = 60;
export const GRAIN_RADIUS = 0.22;
// Muted sand. 3.7:1 against the clean filter fill and 7.0:1 against the
// fully fouled one (test/filterGrain.test.ts holds both above 3:1).
export const GRAIN_COLOR = "#b9a57a";
export const FILTER_CLEAN_FILL = "#3a4a5e";
export const FILTER_FOULED_FILL = "#181c22";
// The fan bar: what the air needs, and what the dust adds.
export const BAR_CLEAN_COLOR = "#c3d0e2";
export const BAR_DUST_COLOR = "#e8913a";
export const BAR_TRACK_COLOR = "#0d1420";

export interface Dot {
  x: number;
  y: number;
}

// FNV-1a over the region id: the seed, so the same filter always gets the
// same grain.
function seedOf(key: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < key.length; i++) {
    h ^= key.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h >>> 0;
}

// How many dots a fouling level draws: linear up to the fouling cap, never
// more than MAX_GRAIN, none at zero.
export function grainCount(foulingPct: number, capPct: number): number {
  if (!(foulingPct > 0) || !(capPct > 0)) return 0;
  return Math.min(MAX_GRAIN, Math.max(0, Math.round((foulingPct / capPct) * MAX_GRAIN)));
}

// The first `count` dots of one fixed sequence inside the box, from a small
// LCG keyed by `key`. More fouling appends dots and moves none, so the grain
// never shimmers between ticks.
export function grainDots(
  key: string, x: number, y: number, w: number, h: number, count: number,
): Dot[] {
  const n = Math.min(MAX_GRAIN, Math.max(0, Math.floor(count)));
  const pad = GRAIN_RADIUS + 0.15;
  let s = seedOf(key) || 1;
  const next = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
  const dots: Dot[] = [];
  for (let i = 0; i < n; i++) {
    dots.push({
      x: x + pad + next() * (w - 2 * pad),
      y: y + pad + next() * (h - 2 * pad),
    });
  }
  return dots;
}

export interface DustReadout {
  line1: string;        // "dust 30 %"
  line2: string | null; // "change: −10 W", the heat warning, or nothing
  dustW: number;        // fanPowerW − fanPowerCleanW, never negative
  atCeiling: boolean;
}

// The two lines on the filter. At the fan cap the airflow is short, not
// held, so the split understates the cost and the label says heat instead.
export function dustReadout(s: {
  poweredOn: boolean;
  foulingPct: number;
  fanPowerW: number;
  fanPowerCleanW: number;
  fanCeiling: boolean;
}): DustReadout {
  const dustW = Math.max(0, s.fanPowerW - s.fanPowerCleanW);
  const line1 = `dust ${s.foulingPct.toFixed(0)} %`;
  if (!s.poweredOn || !(s.foulingPct > 0)) {
    return { line1, line2: null, dustW: s.poweredOn ? dustW : 0, atCeiling: false };
  }
  if (s.fanCeiling) {
    return { line1, line2: "fans at max: dust now costs heat", dustW, atCeiling: true };
  }
  return { line1, line2: `change: −${dustW.toFixed(0)} W`, dustW, atCeiling: false };
}

export interface FanSplit {
  perFanW: number;   // one live fan's share of the fan bill
  cleanFrac: number; // the part of the bar the air needs, 0..1
  dustFrac: number;  // the part the dust adds, 0..1
}

// One live fan's bar. Its full width is that fan's share of the fan power;
// the split is clean against dust. Null when there is no bill to draw.
export function fanSplit(s: {
  poweredOn: boolean;
  aliveFans: number;
  fanPowerW: number;
  fanPowerCleanW: number;
}): FanSplit | null {
  if (!s.poweredOn || s.aliveFans <= 0 || !(s.fanPowerW > 0)) return null;
  const cleanFrac = Math.max(0, Math.min(1, s.fanPowerCleanW / s.fanPowerW));
  return { perFanW: s.fanPowerW / s.aliveFans, cleanFrac, dustFrac: 1 - cleanFrac };
}

// WCAG relative luminance contrast between two #rrggbb colours.
export function contrast(a: string, b: string): number {
  const lum = (hex: string) => {
    const lin = (i: number) => {
      const c = parseInt(hex.slice(i, i + 2), 16) / 255;
      return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    };
    return 0.2126 * lin(1) + 0.7152 * lin(3) + 0.0722 * lin(5);
  };
  const [hi, lo] = [lum(a), lum(b)].sort((p, q) => q - p);
  return (hi + 0.05) / (lo + 0.05);
}
