// DCI-181: the air and the pressure, drawn. Pure helpers for TowerView: one
// arrow per fan bank as wide as its air, the rear exits, the pressure column
// on the square law, the seam ticks, and the other fan layouts redrawn at
// full speed. All coordinates are the anatomy's own units.

import type { LayoutRow, TowerRegion } from "./types";

export interface BankFlow {
  id: string; // the fan bank's region id
  cfm: number;
  out?: boolean; // turned round to exhaust
}

export interface Arrow {
  id: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  width: number;
  cfm: number;
  out: boolean;
  labelX: number;
  labelY: number;
  anchor: "start" | "end";
}

// Stroke width for a flow, on one scale for every step and layout: 220 CFM is
// the largest bank at full speed (the two front fans).
export const LARGEST_BANK_CFM = 220;
export function strokeFor(cfm: number): number {
  return 0.25 + (1.2 * cfm) / LARGEST_BANK_CFM;
}

// One arrow per bank, placed from the region's shape and position: a tall bank
// is on the front face, a wide one is on the roof or the floor.
export function bankArrows(regions: TowerRegion[], banks: BankFlow[]): Arrow[] {
  const arrows: Arrow[] = [];
  const midY = Math.max(...regions.map((r) => r.y + r.h)) / 2;
  for (const bank of banks) {
    const r = regions.find((g) => g.id === bank.id);
    if (!r || bank.cfm <= 0) continue;
    let p: [number, number, number, number, number, number];
    if (r.h > r.w) {
      const x = r.x + r.w + 0.6;
      const y = r.y + r.h / 2;
      p = [x, y, x + 6.4, y, x + 0.4, y - 1.4];
    } else if (r.y < midY) {
      // below the radiator it blows through
      const x = r.x + r.w / 2;
      const y = r.y + r.h + 5.4;
      p = [x, y, x, y + 3.4, x + 1.6, y + 2.4];
    } else {
      const x = r.x + r.w / 2;
      const y = r.y - 0.6;
      p = [x, y, x, y - 6.4, x + 1.6, y - 3];
    }
    const [sx, sy, ex, ey, labelX, labelY] = p;
    const out = !!bank.out;
    arrows.push({
      id: bank.id,
      x1: out ? ex : sx,
      y1: out ? ey : sy,
      x2: out ? sx : ex,
      y2: out ? sy : ey,
      width: strokeFor(bank.cfm),
      cfm: bank.cfm,
      out,
      labelX,
      labelY,
      anchor: "start",
    });
  }
  return arrows;
}

// The rear face: the two passive openings, and the added rear fan if a layout
// has one. Each arrow stops at the inner face of the vent it leaves by, so the
// vent keeps its label. Flows of zero draw nothing.
export function exitArrows(regions: TowerRegion[], rearCfm: number, slotCfm: number, fanOutCfm: number): Arrow[] {
  const arrows: Arrow[] = [];
  const push = (id: string, x1: number, y: number, x2: number, cfm: number, labelY: number) => {
    if (cfm <= 0) return;
    arrows.push({ id, x1, y1: y, x2, y2: y, width: strokeFor(cfm), cfm, out: true, labelX: 92, labelY, anchor: "end" });
  };
  const rear = regions.find((r) => r.id === "rear-vent");
  const slot = regions.find((r) => r.id === "slot-vent");
  if (rear) {
    push("rear-vent", rear.x - 9, rear.y + rear.h / 2, rear.x - 0.2, rearCfm, rear.y + rear.h / 2 - 1.6);
    push("rear-fan", rear.x - 9, rear.y + 3, rear.x - 0.2, fanOutCfm, rear.y + 1.4);
  }
  if (slot) {
    const y = slot.y + slot.h * 0.75;
    push("slot-vent", slot.x - 7, y, slot.x - 0.2, slotCfm, y + 2.6);
  }
  return arrows;
}

// 16 Pa is the as-built case at full speed.
export function pressureColumn(pa: number, maxPa = 16): { h: number; negative: boolean; label: string } {
  return { h: Math.min(1, Math.abs(pa) / maxPa), negative: pa < 0, label: `${pa} Pa` };
}

// The vent constant implied by the engine's numbers: 480 CFM gives 16 Pa.
export const VENT_K = 120;
export function squareLaw(k = VENT_K, points = 24): [number, number][] {
  const max = 4 * k; // 16 Pa
  return Array.from({ length: points }, (_, i) => {
    const cfm = (max * i) / (points - 1);
    return [cfm, (cfm / k) ** 2];
  });
}

export interface Tick {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  inward: boolean;
}

// Places along the case outline clear of fans, filters and vents. They mark
// where a sealed case can still leak; no leak path is modelled.
const SEAMS: Record<"top" | "bottom" | "front" | "rear", number[]> = {
  top: [8, 14, 82, 90],
  bottom: [8, 14, 72, 86],
  front: [4, 58],
  rear: [3, 50, 58],
};

// Outward while the case is above the room, inward once air comes in
// unfiltered, nothing while nothing turns.
export function seamTicks(
  size: { width: number; height: number },
  pa: number,
  unfilteredCfm: number,
): Tick[] {
  const inward = unfilteredCfm > 0;
  if (!inward && pa <= 0) return [];
  const IN = 0.5;
  const OUT = -1.7;
  const ends = (ax: number, ay: number, bx: number, by: number): Tick =>
    inward ? { x1: bx, y1: by, x2: ax, y2: ay, inward } : { x1: ax, y1: ay, x2: bx, y2: by, inward };
  const { width: w, height: h } = size;
  return [
    ...SEAMS.top.map((x) => ends(x, IN, x, OUT)),
    ...SEAMS.bottom.map((x) => ends(x, h - IN, x, h - OUT)),
    ...SEAMS.front.map((y) => ends(IN, y, OUT, y)),
    ...SEAMS.rear.map((y) => ends(w - IN, y, w - OUT, y)),
  ];
}

// The layout rows carry totals only. Each bank's full-speed flow, which banks
// the flipped layout turns round, and the 80 / 20 vent split are the engine's
// (FANS, LAYOUTS, VENT_SHARE); airGlyphs.test.ts holds these to them.
export const FULL_SPEED_BANKS = { "fans-front": 220, "fans-bottom": 140, "fans-top": 120 } as const;
export const FLIPPED_OUT: readonly string[] = ["fans-bottom", "fans-top"];
export const REAR_SHARE = 0.8;

export interface Balance {
  layout: string;
  banks: BankFlow[];
  rear: number;
  slot: number;
  fanOut: number; // an added exhaust fan at the rear, not a turned bank
  pa: number;
  unfiltered: number;
}

export function layoutBalance(row: LayoutRow): Balance {
  const flipped = row.id === "flipped";
  const rear = Math.round(row.passiveOutCfm * REAR_SHARE);
  return {
    layout: row.id,
    banks: Object.entries(FULL_SPEED_BANKS).map(([id, cfm]) => ({
      id,
      cfm,
      out: flipped && FLIPPED_OUT.includes(id),
    })),
    rear,
    slot: row.passiveOutCfm - rear,
    fanOut: flipped ? 0 : row.fanOutCfm,
    pa: row.pressurePa,
    unfiltered: row.unfilteredInCfm,
  };
}

// "= 288 in" when what leaves equals what comes in by the fans; null when
// nothing moves or the two differ (the flipped layout, which also takes air
// in through its gaps).
export function balanceMark(banks: BankFlow[], rear: number, slot: number, fanOut: number): string | null {
  const into = banks.filter((b) => !b.out).reduce((n, b) => n + b.cfm, 0);
  const outOf = banks.filter((b) => b.out).reduce((n, b) => n + b.cfm, 0) + rear + slot + fanOut;
  return into > 0 && into === outOf ? `= ${into} in` : null;
}
