// DCI-061: the picture behind each content profile, and which backlight
// zones it lights. Pure data and arithmetic: no React, no DOM, no clock,
// no randomness, so the same state always paints the same picture.
//
// A scene only ORDERS the zones (brightest first). How many are lit comes
// from the trace's litFraction, so the drawing cannot disagree with the
// watts. Where a scene and the engine's lit constant disagree, the
// constant wins; test/scenes.test.ts prints the gap for each scene.
//
// Everything here is a drawing aid. The engine models no pixels and no
// halo optics; the scenes and the halo are illustrations.

import type { ContentProfile } from "./types";

export const ZONE_COLS = 20;
export const ZONE_ROWS = 10;
export const ZONE_COUNT = ZONE_COLS * ZONE_ROWS;

// Each zone is sampled on a fixed SAMPLES × SAMPLES grid of points.
export const SAMPLES = 6;
// A zone "wants light" when its brightest sampled pixel is above this.
export const LIT_THRESHOLD = 0.2;
// A driven zone whose own pixels average below this is mostly black, so
// the light it throws shows as a halo.
export const HALO_MEAN_BELOW = 0.1;
// Panel width ÷ height as drawn (the anatomy's panel region is 92 × 34).
// MonitorView passes the real ratio; this is the default for tests.
export const DEFAULT_ASPECT = 92 / 34;
// Exponent that turns a light fraction into a drawn level, so the 4 %
// dimming floor is visible on a dark drawing (the usual display gamma;
// a drawing choice, not an engine quantity).
export const DRAW_GAMMA = 2.2;

// Primitives live on a 0–1 unit square (x across, y down). Y is relative
// luminance, 0–1. A later primitive paints over an earlier one.
//   rect: a filled rectangle.
//   disc: a circle on screen; r is a fraction of the panel HEIGHT.
//   text: a bar of glyph-like strokes filling the given box.
// `ink` marks a primitive darker than what it sits on (grid lines, dark
// text): it is drawn as black at opacity 1 − Y instead of white at Y.
// `color` is the drawn tint only; sampling reads Y.
export type Prim =
  | { kind: "rect"; x: number; y: number; w: number; h: number; Y: number; ink?: boolean; color?: string }
  | { kind: "disc"; cx: number; cy: number; r: number; Y: number; ink?: boolean; color?: string }
  | { kind: "text"; x: number; y: number; w: number; h: number; Y: number; ink?: boolean; color?: string };

export interface Scene {
  background: number;
  prims: Prim[];
  caption: string;
}

export type TextPrim = Extract<Prim, { kind: "text" }>;

// The strokes of a text bar, in unit coordinates. The sampler and the
// renderer both read this list, so what is sampled is what is drawn.
export function textGlyphs(
  p: TextPrim, aspect: number = DEFAULT_ASPECT,
): { x: number; y: number; w: number; h: number }[] {
  const pitch = (p.h * 0.8) / aspect;
  const count = Math.floor(p.w / pitch);
  const out: { x: number; y: number; w: number; h: number }[] = [];
  for (let i = 0; i < count; i++) {
    if (i % 6 === 5) continue; // a word space
    out.push({ x: p.x + i * pitch, y: p.y, w: pitch * 0.6, h: p.h });
  }
  return out;
}

function covers(p: Prim, x: number, y: number, aspect: number): boolean {
  if (p.kind === "disc") {
    const dx = (x - p.cx) * aspect;
    const dy = y - p.cy;
    return dx * dx + dy * dy <= p.r * p.r;
  }
  if (x < p.x || x > p.x + p.w || y < p.y || y > p.y + p.h) return false;
  if (p.kind === "rect") return true;
  const pitch = (p.h * 0.8) / aspect;
  const i = Math.floor((x - p.x) / pitch);
  if (i >= Math.floor(p.w / pitch) || i % 6 === 5) return false;
  return x - (p.x + i * pitch) <= pitch * 0.6;
}

// Relative luminance of the scene at one point: the topmost primitive
// covering it, else the background.
export function lumAt(
  scene: Scene, x: number, y: number, aspect: number = DEFAULT_ASPECT,
): number {
  for (let i = scene.prims.length - 1; i >= 0; i--) {
    if (covers(scene.prims[i], x, y, aspect)) return scene.prims[i].Y;
  }
  return scene.background;
}

export interface ZoneStats {
  peak: number[]; // brightest sampled pixel per zone, row-major
  mean: number[]; // average sampled pixel per zone, row-major
}

export function zoneStats(
  scene: Scene, cols: number = ZONE_COLS, rows: number = ZONE_ROWS,
  aspect: number = DEFAULT_ASPECT,
): ZoneStats {
  const peak: number[] = [];
  const mean: number[] = [];
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      let top = 0;
      let sum = 0;
      for (let j = 0; j < SAMPLES; j++) {
        for (let i = 0; i < SAMPLES; i++) {
          const x = (c + (i + 0.5) / SAMPLES) / cols;
          const y = (r + (j + 0.5) / SAMPLES) / rows;
          const v = lumAt(scene, x, y, aspect);
          if (v > top) top = v;
          sum += v;
        }
      }
      peak.push(top);
      mean.push(sum / (SAMPLES * SAMPLES));
    }
  }
  return { peak, mean };
}

// Peak, not mean: a zone must light for its brightest pixel.
export function zonePeaks(
  scene: Scene, cols: number = ZONE_COLS, rows: number = ZONE_ROWS,
  aspect: number = DEFAULT_ASPECT,
): number[] {
  return zoneStats(scene, cols, rows, aspect).peak;
}

// Deterministic 0–1 pseudo-pattern, used only to break ties between zones
// of equal peak.
export function cellHash(r: number, c: number, salt: number): number {
  const x = Math.sin(r * 127.1 + c * 311.7 + salt * 74.7) * 43758.5453;
  return x - Math.floor(x);
}

// Zone indices, brightest first; ties by hash, then by index.
export function zoneOrder(peaks: number[], cols: number = ZONE_COLS): number[] {
  const hash = peaks.map((_, i) => cellHash(Math.floor(i / cols), i % cols, 1));
  return peaks
    .map((_, i) => i)
    .sort((a, b) => peaks[b] - peaks[a] || hash[a] - hash[b] || a - b);
}

// The first n zones of the order. Because the order does not depend on n,
// a zone lit at n stays lit at n + 1: playback never flickers a zone off
// as the lit count rises.
export function pickDriven(
  peaks: number[], n: number, cols: number = ZONE_COLS,
): number[] {
  const count = Math.max(0, Math.min(peaks.length, Math.round(n)));
  return zoneOrder(peaks, cols).slice(0, count);
}

// How many of the drawn zones are driven. The count comes from the trace
// (litFraction), never from the scene; with dimming off every zone is on.
export function drivenCount(
  litFraction: number, dimming: boolean, total: number = ZONE_COUNT,
): number {
  if (!dimming) return total;
  return Math.max(0, Math.min(total, Math.round(total * litFraction)));
}

export interface ZonePlan {
  n: number;
  driven: boolean[]; // row-major
  halo: boolean[];   // row-major; driven zones that are mostly black
  peak: number[];
  mean: number[];
}

export function zonePlan(
  content: ContentProfile, litFraction: number, dimming: boolean,
  aspect: number = DEFAULT_ASPECT,
): ZonePlan {
  const { peak, mean } = zoneStats(SCENES[content], ZONE_COLS, ZONE_ROWS, aspect);
  const n = drivenCount(litFraction, dimming, peak.length);
  const driven = peak.map(() => false);
  for (const i of pickDriven(peak, n)) driven[i] = true;
  // With every zone on there is no dark neighbour to spill onto: the
  // whole field glows instead, so no halo is drawn.
  const halo = driven.map(
    (d, i) => d && n < peak.length && mean[i] < HALO_MEAN_BELOW,
  );
  return { n, driven, halo, peak, mean };
}

// The drawn level of an undriven zone relative to a driven one.
export function floorLevel(zoneFloorFraction: number): number {
  if (!(zoneFloorFraction > 0)) return 0;
  return Math.min(1, Math.pow(zoneFloorFraction, 1 / DRAW_GAMMA));
}

// --- The four scenes ---------------------------------------------------

// A star inside zone (col, row); fx, fy place it within the zone.
function star(col: number, row: number, fx: number, fy: number, r: number, Y: number): Prim {
  return {
    kind: "disc",
    cx: (col + fx) / ZONE_COLS,
    cy: (row + fy) / ZONE_ROWS,
    r,
    Y,
  };
}

const NIGHT_SKY: Scene = {
  background: 0.01,
  caption: "night sky with subtitles",
  prims: [
    star(1, 0, 0.5, 0.5, 0.017, 0.7),
    star(4, 1, 0.4, 0.6, 0.017, 0.9),
    star(7, 0, 0.6, 0.45, 0.017, 0.6),
    star(10, 2, 0.5, 0.5, 0.017, 0.8),
    star(13, 0, 0.35, 0.55, 0.017, 0.65),
    star(16, 1, 0.55, 0.4, 0.017, 0.95),
    star(18, 3, 0.5, 0.6, 0.017, 0.6),
    star(2, 3, 0.6, 0.5, 0.017, 0.75),
    star(5, 4, 0.45, 0.45, 0.017, 0.6),
    star(8, 3, 0.5, 0.55, 0.017, 0.85),
    star(12, 4, 0.6, 0.5, 0.017, 0.7),
    star(15, 5, 0.4, 0.5, 0.017, 0.65),
    star(0, 6, 0.55, 0.5, 0.017, 0.6),
    star(3, 6, 0.5, 0.4, 0.017, 0.8),
    star(9, 6, 0.45, 0.55, 0.017, 0.7),
    star(18, 6, 0.45, 0.45, 0.017, 0.8),
    // One subtitle line near the bottom.
    { kind: "text", x: 0.3, y: 0.846, w: 0.4, h: 0.025, Y: 0.8 },
  ],
};

const DESKTOP_WINDOW: Scene = {
  background: 0.08,
  caption: "a window on a dark desktop",
  prims: [
    { kind: "rect", x: 0.11, y: 0.12, w: 0.48, h: 0.76, Y: 0.85 },
    { kind: "rect", x: 0.11, y: 0.12, w: 0.48, h: 0.05, Y: 0.5, ink: true },
    { kind: "text", x: 0.14, y: 0.24, w: 0.3, h: 0.03, Y: 0.25, ink: true },
    { kind: "text", x: 0.14, y: 0.33, w: 0.4, h: 0.03, Y: 0.25, ink: true },
    { kind: "text", x: 0.14, y: 0.42, w: 0.36, h: 0.03, Y: 0.25, ink: true },
    { kind: "text", x: 0.14, y: 0.51, w: 0.22, h: 0.03, Y: 0.25, ink: true },
    { kind: "text", x: 0.14, y: 0.66, w: 0.38, h: 0.03, Y: 0.25, ink: true },
    { kind: "text", x: 0.14, y: 0.75, w: 0.28, h: 0.03, Y: 0.25, ink: true },
    // Taskbar along the bottom edge.
    { kind: "rect", x: 0, y: 0.92, w: 1, h: 0.08, Y: 0.3, color: "#a9bfe6" },
  ],
};

function sheetLines(): Prim[] {
  const out: Prim[] = [];
  for (let k = 1; k < 12; k++) {
    out.push({ kind: "rect", x: 0.1, y: 0.08 * k + 0.035, w: 0.9, h: 0.006, Y: 0.6, ink: true });
  }
  for (let k = 1; k < 8; k++) {
    out.push({ kind: "rect", x: 0.1 + 0.1125 * k, y: 0, w: 0.002, h: 1, Y: 0.6, ink: true });
  }
  return out;
}

const SPREADSHEET: Scene = {
  // The dark strip on the left is the application's sidebar; the sheet
  // itself is near white.
  background: 0.04,
  caption: "a spreadsheet",
  prims: [
    { kind: "rect", x: 0.1, y: 0, w: 0.9, h: 1, Y: 0.9 },
    { kind: "rect", x: 0.1, y: 0, w: 0.9, h: 0.075, Y: 0.72, ink: true },
    ...sheetLines(),
    { kind: "rect", x: 0.03, y: 0.08, w: 0.04, h: 0.06, Y: 0.15 },
    { kind: "rect", x: 0.03, y: 0.24, w: 0.04, h: 0.06, Y: 0.15 },
    { kind: "rect", x: 0.03, y: 0.4, w: 0.04, h: 0.06, Y: 0.15 },
    { kind: "rect", x: 0.03, y: 0.56, w: 0.04, h: 0.06, Y: 0.15 },
  ],
};

const SUNSET: Scene = {
  background: 0.03,
  caption: "a sunset with the sun in frame",
  prims: [
    { kind: "rect", x: 0, y: 0, w: 1, h: 0.4, Y: 0.45, color: "#ffb070" },
    { kind: "rect", x: 0, y: 0.27, w: 1, h: 0.13, Y: 0.6, color: "#ffc98a" },
    { kind: "disc", cx: 0.5, cy: 0.3, r: 0.09, Y: 1, color: "#fff6dc" },
    // The sun's glitter path on the water.
    { kind: "rect", x: 0.46, y: 0.4, w: 0.08, h: 0.5, Y: 0.55, color: "#ffc98a" },
  ],
};

export const SCENES: Record<ContentProfile, Scene> = {
  dark: NIGHT_SKY,
  mixed: DESKTOP_WINDOW,
  bright: SPREADSHEET,
  hdr: SUNSET,
};
