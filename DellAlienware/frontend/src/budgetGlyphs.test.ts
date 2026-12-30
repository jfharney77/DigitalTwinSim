import { describe, expect, it } from "vitest";
import {
  FLOW_HAIRLINE,
  flowWidth,
  gaugeFill,
  gaugeScale,
  gaugeSentence,
  squeeze,
} from "./budgetGlyphs";

// The m18 R2 in Performance mode from 40%, as engine.py serves it. The backend
// pins the same watts in tests/test_battery_clock.py
// (test_the_six_rows_the_budget_drawing_is_specified_on).
const B280 = { watts: 280, recognized: true };
const B360 = { watts: 360, recognized: true };
const UNKNOWN = { watts: 280, recognized: false };

const st = (
  acW: number,
  systemW: number,
  chargeW: number,
  batteryW: number,
  budgetW: number,
  chargeCeilingW: number,
  phase: "steady" | "charge" | "off" = "steady",
) => ({ acW, systemW, chargeW, batteryW, budgetW, chargeCeilingW, phase });

const full280 = st(280, 307.2, 0, 27.2, 280, 77.6);
const full360 = st(360, 307.2, 52.8, 0, 360, 77.6);
const game360 = st(331.4, 253.8, 77.6, 0, 360, 77.6);
const game280 = st(280, 253.8, 26.2, 0, 280, 77.6);
const fullUnknown = st(60, 60, 0, 0, 60, 0);
const bulk = st(80.6, 3, 77.6, 0, 280, 77.6, "charge");

describe("gaugeFill", () => {
  it("280 W at full load is full, with the pack's 27.2 W past the end", () => {
    const g = gaugeFill(full280, B280);
    expect(g).toMatchObject({ ratingW: 280, fillW: 280, overflowW: 27.2, withheldW: 0 });
    expect(g.fraction).toBe(1);
  });
  it("360 W at full load is full with nothing over", () => {
    expect(gaugeFill(full360, B360)).toMatchObject({ fraction: 1, overflowW: 0, withheldW: 0 });
  });
  it("360 W gaming is 92.1% full", () => {
    expect(gaugeFill(game360, B360).fraction).toBeCloseTo(0.9206, 3);
  });
  it("280 W gaming is full with nothing over", () => {
    expect(gaugeFill(game280, B280)).toMatchObject({ fraction: 1, overflowW: 0 });
  });
  it("the unrecognized 280 W brick delivers 60 W and 220 W is withheld", () => {
    const g = gaugeFill(fullUnknown, UNKNOWN);
    expect(g.fraction).toBeCloseTo(0.214, 3);
    expect(g).toMatchObject({ fillW: 60, withheldW: 220, overflowW: 0 });
  });
  it("a bulk charge step is 80.6 W of the rating", () => {
    expect(gaugeFill(bulk, B280)).toMatchObject({ fillW: 80.6, overflowW: 0, withheldW: 0 });
    expect(gaugeFill(bulk, B360).fraction).toBeCloseTo(80.6 / 360, 6);
  });
  it("before the handshake nothing is over or withheld", () => {
    const unplugged = st(0, 3, 0, 3, 0, 0, "off");
    expect(gaugeFill(unplugged, UNKNOWN)).toMatchObject({
      fillW: 0, fraction: 0, overflowW: 0, withheldW: 0,
    });
  });
  it("a trace without budgetW (the diagnostics walk) shows no overflow", () => {
    const { budgetW: _b, chargeCeilingW: _c, ...bare } = full280;
    expect(gaugeFill(bare, B280).overflowW).toBe(0);
  });
});

describe("flowWidth", () => {
  it("keeps a hairline at 0 W and stays visible at 3 W", () => {
    expect(flowWidth(0)).toBe(FLOW_HAIRLINE);
    expect(flowWidth(3)).toBeCloseTo(0.265, 6);
    expect(flowWidth(3)).toBeGreaterThan(FLOW_HAIRLINE);
  });
  it("is monotone in watts", () => {
    const watts = [0, 3, 26.2, 27.2, 52.8, 60, 77.6, 253.8, 280, 307.2, 331.4, 360, 400];
    const widths = watts.map((w) => flowWidth(w));
    for (let i = 1; i < widths.length; i++) expect(widths[i]).toBeGreaterThan(widths[i - 1]);
  });
  it("clamps at 2.25 units", () => {
    expect(flowWidth(400)).toBe(2.25);
    expect(flowWidth(900)).toBe(2.25);
    expect(flowWidth(-5)).toBe(FLOW_HAIRLINE);
  });
  it("uses one scale, so the widths at the jack add up like the watts", () => {
    // acW = systemW + chargeW - batteryW, minus the hairline each flow carries.
    for (const s of [full280, full360, game360, game280, fullUnknown, bulk]) {
      const span = (w: number) => flowWidth(w) - FLOW_HAIRLINE;
      expect(span(s.acW)).toBeCloseTo(span(s.systemW) + span(s.chargeW) - span(s.batteryW), 9);
    }
  });
});

describe("squeeze", () => {
  it("draws a 77.6 W ghost behind 52.8 W on the 360 W brick at full load", () => {
    expect(squeeze(full360)).toEqual({ liveW: 52.8, ghostW: 77.6, reason: "budget" });
  });
  it("draws a 77.6 W ghost behind 26.2 W on the 280 W brick while gaming", () => {
    expect(squeeze(game280)).toEqual({ liveW: 26.2, ghostW: 77.6, reason: "budget" });
  });
  it("draws none at the full rate, on hybrid power, or with charging disabled", () => {
    expect(squeeze(game360)).toBeNull();
    expect(squeeze(full280)).toBeNull();
    expect(squeeze(fullUnknown)).toBeNull();
  });
  it("draws none before boot, where a lower rate is the taper and not the budget", () => {
    expect(squeeze(st(30.2, 3, 27.2, 0, 280, 77.6, "charge"))).toBeNull();
  });
});

describe("gaugeScale and gaugeSentence", () => {
  it("draws the rating and the overflow on one scale that fits the span", () => {
    const g = gaugeFill(full280, B280);
    const k = gaugeScale(g, 25);
    expect(g.ratingW * k).toBeCloseTo(17.5, 6);
    expect(g.overflowW * k).toBeCloseTo(1.7, 6);
    // Area-51 on a 100 W USB-C charger at full load: 263 W from the pack.
    const wide = gaugeFill(st(100, 363, 0, 263, 100, 76.8), { watts: 100, recognized: true });
    expect((wide.ratingW + wide.overflowW) * gaugeScale(wide, 25)).toBeLessThanOrEqual(25);
    const huge = { ...wide, overflowW: 900 };
    expect((huge.ratingW + huge.overflowW) * gaugeScale(huge, 25)).toBeCloseTo(25, 6);
  });
  it("says the gauge in words", () => {
    expect(gaugeSentence(gaugeFill(full280, B280))).toBe(
      "Adapter 280 of 280 watts, the pack adds 27.2.",
    );
    expect(gaugeSentence(gaugeFill(fullUnknown, UNKNOWN))).toBe(
      "Adapter 60 of 280 watts, 220 withheld by the EC.",
    );
    expect(gaugeSentence(gaugeFill(game360, B360))).toBe("Adapter 331.4 of 360 watts.");
  });
});
