import { describe, expect, it } from "vitest";
import { dayWh, emptyAt, evaluate, maxUnits, wallW, watts, type Constants, type Inputs } from "./cart";

// The constants /api/cart serves (backend/tests/test_cart.py pins them).
const K: Constants = {
  batteryWh: 45,
  chargeEfficiency: 0.95,
  adapterEfficiency: 0.9,
  packW: { standard: 18, express: 36, boost: 47.25 },
};

const SCHOOL_DAY = [
  { hours: 2, watts: 5.5 },
  { hours: 1, watts: 8 },
  { hours: 2, watts: 4 },
  { hours: 3, watts: 0.3 },
];
const LONG_DAY = [
  { hours: 3, watts: 5.5 },
  { hours: 2, watts: 8 },
  { hours: 2, watts: 4 },
  { hours: 1, watts: 0.3 },
];

const BASE: Inputs = {
  day: SCHOOL_DAY,
  healthPct: 100,
  units: 30,
  volts: 120,
  breakerA: 15,
  continuousFraction: 0.8,
  mode: "express",
  bankSize: 0,
};

describe("the day table", () => {
  it("uses 27.9 Wh", () => {
    expect(dayWh(SCHOOL_DAY)).toBeCloseTo(27.9, 9);
  });
  it("leaves 38, 31.1 and 22.5 percent at 100, 90 and 80 percent health", () => {
    const at = (healthPct: number) => evaluate({ ...BASE, healthPct }, K, 0.35);
    expect(at(100).leftWh).toBeCloseTo(17.1, 9);
    expect(at(100).leftPct).toBeCloseTo(38, 9);
    expect(at(90).leftWh).toBeCloseTo(12.6, 9);
    expect(at(90).leftPct).toBeCloseTo(31.11, 2);
    expect(at(80).leftWh).toBeCloseTo(8.1, 9);
    expect(at(80).leftPct).toBeCloseTo(22.5, 9);
    expect(at(80).emptyAtHours).toBeNull();
  });
  it("says when a pack does not last", () => {
    // 50 % health: 22.5 Wh. 11 Wh browsing, 8 Wh call, then 3.5 Wh at 4 W.
    const r = evaluate({ ...BASE, healthPct: 50 }, K, 0.35);
    expect(r.leftWh).toBe(0);
    expect(r.emptyAtHours).toBeCloseTo(3 + 3.5 / 4, 9);
    expect(emptyAt([{ hours: 1, watts: 0 }], 0)).toBeNull();
  });
});

describe("the charge-mode table", () => {
  it("ExpressCharge: 42.1 W a unit, 1,263 W for 30, 34 units under 1,440 W", () => {
    const r = evaluate(BASE, K, 0.35);
    expect(r.unitWallW).toBeCloseTo(42.105, 3);
    expect(Math.round(r.cartW)).toBe(1263);
    expect(r.cartAmps).toBeCloseTo(10.526, 3);
    expect(r.limitW).toBe(1440);
    expect(r.breakerW).toBe(1800);
    expect(r.maxUnits).toBe(34);
    expect(r.overLimit).toBe(false);
  });
  it("Boost after a long day: 55.3 W a unit, 1,658 W for 30, 26 units", () => {
    const r = evaluate({ ...BASE, mode: "boost", day: LONG_DAY }, K, 0.35);
    expect(r.leftPct).toBeCloseTo(9.33, 2);
    expect(r.boostRuns).toBe(true);
    expect(r.unitWallW).toBeCloseTo(55.263, 3);
    expect(Math.round(r.cartW)).toBe(1658);
    expect(r.cartAmps).toBeCloseTo(13.816, 3);
    expect(r.maxUnits).toBe(26);
    expect(r.overLimit).toBe(true);
    expect(r.overBreaker).toBe(false);
  });
  it("Boost in banks of 15 peaks at 829 W", () => {
    const r = evaluate({ ...BASE, mode: "boost", day: LONG_DAY, bankSize: 15 }, K, 0.35);
    expect(r.unitsAtOnce).toBe(15);
    expect(Math.round(r.cartW)).toBe(829);
    expect(r.overLimit).toBe(false);
  });
  it("Boost does not run after the ordinary day: the packs are at 38 percent", () => {
    const r = evaluate({ ...BASE, mode: "boost" }, K, 0.35);
    expect(r.boostRuns).toBe(false);
    expect(Math.round(r.cartW)).toBe(1263);
  });
  it("33 units on Boost pass the breaker's own rating", () => {
    const r = evaluate({ ...BASE, mode: "boost", day: LONG_DAY, units: 33 }, K, 0.35);
    expect(r.overBreaker).toBe(true);
    expect(maxUnits(47.25, 1800, K)).toBe(32);
  });
  it("follows the circuit: 230 V and 13 A at 100 percent carries 54 on Boost", () => {
    const r = evaluate(
      { ...BASE, mode: "boost", day: LONG_DAY, volts: 230, breakerA: 13, continuousFraction: 1 },
      K,
      0.35,
    );
    expect(r.limitW).toBe(2990);
    expect(r.maxUnits).toBe(54);
    expect(r.overLimit).toBe(false);
  });
});

describe("helpers", () => {
  it("wall watts times both efficiencies are the pack's watts", () => {
    expect(wallW(36, K) * 0.9 * 0.95).toBeCloseTo(36, 9);
  });
  it("formats watts", () => {
    expect(watts(1263.16)).toBe("1,263");
    expect(watts(828.9)).toBe("829");
  });
});
