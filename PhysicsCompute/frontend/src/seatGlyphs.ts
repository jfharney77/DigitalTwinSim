// DCI-096: what each GPU seat's air and headroom look like on the system map.
// Pure: no React, no DOM. SystemView draws what this returns, and the same
// values make each region's accessible name, so the picture and the text
// alternative cannot disagree.
//
// A seat is drawn only where the map has a region per GPU position
// (`gpu-<p>`, the XE7745). The XE9680's one HGX region and the rack's trays
// match nothing here, so those two maps get an empty list and draw as before.
//
// All geometry is in the anatomy's own units (the region's x, y, w, h);
// the view adds its margin.
import type { SimState, SystemRegion } from "./types.ts";

/** The colour ramp's scale; the die tick and the limit line sit on it. */
export const T_MIN = 15;
export const T_MAX = 105;
/** Preheat is small beside the ramp, so it gets its own scale at the foot. */
export const PREHEAT_SPAN_C = 10;
export const PREHEAT_BAND = 0.3;
/** The bar is a narrow column, so its label sits beside it, not on it. */
export const PREHEAT_BAR_W = 2.5;
/** The clock notch: a corner cut whose depth is the clock lost. */
export const NOTCH_W = 2;
export const NOTCH_MIN = 0.6;
export const NOTCH_MAX_SHARE = 0.5;

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface SeatGlyph {
  regionId: string;
  /** Engine position, from 0; `seat` is the number on the card. */
  position: number;
  seat: number;
  /** The air this seat breathes, and how much of it the seats before added. */
  inletC: number;
  preheatC: number;
  dieC: number;
  /** Die above its own air. */
  riseC: number;
  /** Degrees left below the throttle line; negative above it. */
  headroomC: number;
  limitC: number;
  clock: number;
  clamped: boolean;
  /** Whole percent of clock lost (one decimal under 1%). */
  clockLostPct: number;
  box: Box;
  /** The bar at the card's foot: its height is the preheat. */
  preheatBar: Box;
  /** The vertical line from the bar's top to the die tick; null when the die
   *  is no warmer than the bar is tall (an idle card). */
  rise: { x: number; y1: number; y2: number } | null;
  tickY: number;
  limitY: number;
  /** Cut from the card's top right corner when the seat is clamped. */
  notch: Box | null;
  preheatLabel: string;
  riseLabel: string;
  /** "1.6° left", "0.3° over", or "−4% clock" when clamped. */
  headroomLabel: string;
  /** For the region's accessible name. */
  aria: string;
}

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const fmt1 = (v: number) => Math.abs(Math.round(v * 10) / 10).toFixed(1);

/** Where a temperature sits on the ramp's scale, as a y inside `box`. */
export function rampY(box: Box, tempC: number): number {
  return box.y + box.h * (1 - clamp01((tempC - T_MIN) / (T_MAX - T_MIN)));
}

function lostPct(clock: number): number {
  const pct = (1 - clock) * 100;
  return pct >= 1 ? Math.round(pct) : Math.round(pct * 10) / 10;
}

export function seatGlyphs(
  state: SimState | null,
  regions: readonly SystemRegion[],
): SeatGlyph[] {
  if (!state || !state.poweredOn) return [];
  const inlets = state.seatInletC ?? [];
  const headrooms = state.seatHeadroomC ?? [];
  if (inlets.length === 0) return [];
  const out: SeatGlyph[] = [];
  for (const r of regions) {
    const m = /^gpu-(\d+)$/.exec(r.id);
    if (!m) continue;
    const p = Number(m[1]);
    if (p >= inlets.length || p >= headrooms.length) continue;
    const painted = state.regionTemps[r.id];
    if (painted === undefined) continue;
    const inletC = inlets[p];
    const headroomC = headrooms[p];
    // The engine does not send its throttle constant. It sends the die to
    // one decimal and the headroom to two, and the line is their sum.
    const limitC = Math.round((painted + headroomC) * 10) / 10;
    const dieC = limitC - headroomC;
    // Position 0 has no seat before it, so its air is the room's.
    const preheatC = inletC - inlets[0];
    const clock = state.clockByPosition[p] ?? 1;
    const clamped = clock < 1 - 1e-9;
    const clockLostPct = clamped ? lostPct(clock) : 0;

    const box: Box = { x: r.x, y: r.y, w: r.w, h: r.h };
    const barH = clamp01(preheatC / PREHEAT_SPAN_C) * PREHEAT_BAND * r.h;
    const preheatBar: Box = { x: r.x + 0.8, y: r.y + r.h - barH, w: PREHEAT_BAR_W, h: barH };
    const tickY = rampY(box, dieC);
    const limitY = rampY(box, limitC);
    const rise =
      tickY < preheatBar.y
        ? { x: preheatBar.x + PREHEAT_BAR_W / 2, y1: preheatBar.y, y2: tickY }
        : null;
    const notch: Box | null = clamped
      ? {
          x: r.x + r.w - NOTCH_W,
          y: r.y,
          w: NOTCH_W,
          h: Math.max(NOTCH_MIN, Math.min(NOTCH_MAX_SHARE * r.h, (1 - clock) * r.h)),
        }
      : null;

    // Judged as it is printed: 0.02 over the line reads "0.0° left", not "0.0° over".
    const under = Math.round(headroomC * 10) >= 0;
    const headroomLabel = clamped
      ? `−${clockLostPct}% clock`
      : under
        ? `${fmt1(headroomC)}° left`
        : `${fmt1(headroomC)}° over`;
    const air = `breathes ${fmt1(inletC)} °C air`;
    const aria = clamped
      ? `${air}, is throttled to ${Math.round(clock * 100)}% clock`
      : under
        ? `${air}, ${fmt1(headroomC)} °C below the throttle line`
        : `${air}, ${fmt1(headroomC)} °C above the throttle line`;

    out.push({
      regionId: r.id,
      position: p,
      seat: p + 1,
      inletC,
      preheatC,
      dieC,
      riseC: dieC - inletC,
      headroomC,
      limitC,
      clock,
      clamped,
      clockLostPct,
      box,
      preheatBar,
      rise,
      tickY,
      limitY,
      notch,
      preheatLabel: `+${fmt1(preheatC)}°`,
      riseLabel: `↑${fmt1(dieC - inletC)}°`,
      headroomLabel,
      aria,
    });
  }
  return out.sort((a, b) => a.position - b.position);
}

/** One dashed throttle line per row of cards, spanning the row. */
export function limitLines(glyphs: readonly SeatGlyph[]): { x1: number; x2: number; y: number; limitC: number }[] {
  const rows = new Map<number, SeatGlyph[]>();
  for (const g of glyphs) rows.set(g.box.y, [...(rows.get(g.box.y) ?? []), g]);
  return [...rows.values()].map((row) => ({
    x1: Math.min(...row.map((g) => g.box.x)) - 0.6,
    x2: Math.max(...row.map((g) => g.box.x + g.box.w)) + 0.6,
    y: row[0].limitY,
    limitC: row[0].limitC,
  }));
}

export interface ChainLink {
  from: number;
  to: number;
  /** A chevron between two cards in one row, or a path that wraps to the next row. */
  kind: "step" | "wrap";
  /** The chevron's tip (step) or the path's corners (wrap), the arrowhead at the last. */
  points: [number, number][];
}

/** The order the model warms the seats in: position p hands its air to p + 1. */
export function seatChain(glyphs: readonly SeatGlyph[]): ChainLink[] {
  const links: ChainLink[] = [];
  for (let i = 0; i + 1 < glyphs.length; i++) {
    const a = glyphs[i];
    const b = glyphs[i + 1];
    if (b.position !== a.position + 1) continue;
    if (a.box.y === b.box.y) {
      links.push({
        from: a.position,
        to: b.position,
        kind: "step",
        points: [[(a.box.x + a.box.w + b.box.x) / 2, a.box.y + a.box.h / 2]],
      });
    } else {
      const midY = (a.box.y + a.box.h + b.box.y) / 2;
      links.push({
        from: a.position,
        to: b.position,
        kind: "wrap",
        points: [
          [a.box.x + a.box.w - 1, a.box.y + a.box.h],
          [a.box.x + a.box.w - 1, midY],
          [b.box.x + 1, midY],
          [b.box.x + 1, b.box.y],
        ],
      });
    }
  }
  return links;
}

/** The model's preheat per seat, read from the trace; 0 with fewer than two seats. */
export function preheatPerSeatC(glyphs: readonly SeatGlyph[]): number {
  if (glyphs.length < 2) return 0;
  return Math.round((glyphs[1].inletC - glyphs[0].inletC) * 100) / 100;
}

/** The staircase is the model's assumption, and the map says so. */
export function chainCaption(glyphs: readonly SeatGlyph[]): string {
  const per = preheatPerSeatC(glyphs);
  return per > 0 ? `+${fmt1(per)} °C air per seat in this order (model estimate)` : "";
}
