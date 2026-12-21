// The cart and day arithmetic on the reader's own numbers. A second
// implementation of backend/app/power.py: it takes every constant as an
// argument (the page hands it the ones /api/cart serves) and cart.test.ts
// pins it to the same figures the backend's tests pin.

export type ChargeMode = "standard" | "express" | "boost";

export interface Segment {
  hours: number;
  watts: number;
}

// What /api/cart serves, as far as this arithmetic needs it.
export interface Constants {
  batteryWh: number;
  chargeEfficiency: number;
  adapterEfficiency: number;
  // Watts into one pack at the start of a charge, by mode.
  packW: Record<ChargeMode, number>;
}

export interface Inputs {
  day: Segment[];
  healthPct: number;
  units: number;
  volts: number;
  breakerA: number;
  continuousFraction: number;
  mode: ChargeMode;
  // 0: all at once.
  bankSize: number;
}

export interface Result {
  dayWh: number;
  usableWh: number;
  leftWh: number;
  leftPct: number;
  // Hours into the day at which the pack is empty, or null if it lasts.
  emptyAtHours: number | null;
  unitWallW: number;
  unitsAtOnce: number;
  cartW: number;
  cartAmps: number;
  limitW: number;
  breakerW: number;
  maxUnits: number;
  overLimit: boolean;
  overBreaker: boolean;
  // Whether the chosen mode's power runs at all from this arrival level.
  boostRuns: boolean;
}

export function dayWh(day: Segment[]): number {
  return day.reduce((sum, s) => sum + s.hours * s.watts, 0);
}

// Hours into the day at which `usableWh` is spent, or null.
export function emptyAt(day: Segment[], usableWh: number): number | null {
  let left = usableWh;
  let t = 0;
  for (const s of day) {
    const need = s.hours * s.watts;
    if (need > left + 1e-9) return t + (s.watts > 0 ? left / s.watts : 0);
    left -= need;
    t += s.hours;
  }
  return null;
}

export function wallW(packW: number, k: Constants): number {
  return packW / (k.chargeEfficiency * k.adapterEfficiency);
}

export function maxUnits(packW: number, watts: number, k: Constants): number {
  const each = wallW(packW, k);
  return each > 0 ? Math.floor(watts / each + 1e-9) : 0;
}

// Boost's power applies below this share of the pack (Dell's 35 percent).
export function evaluate(inp: Inputs, k: Constants, boostUntil: number): Result {
  const used = dayWh(inp.day);
  const usableWh = (k.batteryWh * inp.healthPct) / 100;
  const leftWh = Math.max(0, usableWh - used);
  const leftPct = usableWh > 0 ? (100 * leftWh) / usableWh : 0;
  const boostRuns = inp.mode === "boost" && leftPct < 100 * boostUntil;
  // Above Boost's range a pack on Boost charges at the ExpressCharge power.
  const packW = inp.mode === "boost" && !boostRuns ? k.packW.express : k.packW[inp.mode];
  const unitWallW = wallW(packW, k);
  const unitsAtOnce =
    inp.bankSize > 0 ? Math.min(inp.bankSize, inp.units) : inp.units;
  const cartW = unitsAtOnce * unitWallW;
  const breakerW = inp.volts * inp.breakerA;
  const limitW = breakerW * inp.continuousFraction;
  return {
    dayWh: used,
    usableWh,
    leftWh,
    leftPct,
    emptyAtHours: emptyAt(inp.day, usableWh),
    unitWallW,
    unitsAtOnce,
    cartW,
    cartAmps: inp.volts > 0 ? cartW / inp.volts : 0,
    limitW,
    breakerW,
    maxUnits: maxUnits(packW, limitW, k),
    overLimit: cartW > limitW + 1e-9,
    overBreaker: cartW > breakerW + 1e-9,
    boostRuns,
  };
}

// 1263.2 -> "1,263"
export function watts(n: number): string {
  return Math.round(n).toLocaleString("en-US");
}
