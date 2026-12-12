import { describe, expect, it } from "vitest";
import { BEAD_MAX, BEAD_MIN, beadRadius, flowTicks, hatchMarks, hatchSpacing } from "./linkGlyphs";

describe("beadRadius", () => {
  it("gives an idle link the smallest bead", () => {
    expect(beadRadius(1)).toBe(BEAD_MIN);
    expect(beadRadius(0.5)).toBe(BEAD_MIN);
    expect(beadRadius(Number.NaN)).toBe(BEAD_MIN);
  });
  it("adds 0.45 for each doubling and is about 1.85 at the knee", () => {
    expect(beadRadius(2)).toBeCloseTo(0.8, 6);
    expect(beadRadius(4)).toBeCloseTo(1.25, 6);
    expect(beadRadius(10)).toBeCloseTo(1.845, 2);
  });
  it("is monotone and clamped", () => {
    let last = 0;
    for (let m = 1; m <= 120; m += 0.25) {
      const r = beadRadius(m);
      expect(r).toBeGreaterThanOrEqual(last);
      expect(r).toBeGreaterThanOrEqual(BEAD_MIN);
      expect(r).toBeLessThanOrEqual(BEAD_MAX);
      last = r;
    }
    expect(beadRadius(66.667)).toBe(BEAD_MAX);
  });
  it("keeps the engine's steady loads near the minimum", () => {
    // 1 + 0.2 rho at 42.8%: the worst link of the steady preset.
    expect(beadRadius(1.086)).toBeLessThan(BEAD_MIN + 0.06);
  });
});

describe("hatchSpacing", () => {
  it("has no hatch on a healthy or absent link", () => {
    expect(hatchSpacing(null)).toBeNull();
    expect(hatchSpacing(undefined)).toBeNull();
    expect(hatchSpacing(0)).toBeNull();
  });
  it("runs from 3.0 at 1e-6 to 0.6 at 1e-2", () => {
    expect(hatchSpacing(1e-6)).toBeCloseTo(3.0, 9);
    expect(hatchSpacing(1e-12)).toBeCloseTo(3.0, 9);
    expect(hatchSpacing(1e-2)).toBeCloseTo(0.6, 9);
    expect(hatchSpacing(0.5)).toBeCloseTo(0.6, 9);
  });
  it("is between the ends at 1e-3, and linear in log10", () => {
    const s = hatchSpacing(1e-3)!;
    expect(s).toBeGreaterThan(0.6);
    expect(s).toBeLessThan(3.0);
    expect(s).toBeCloseTo(1.2, 9);
    expect(hatchSpacing(1e-4)).toBeCloseTo(1.8, 9);
  });
  it("is denser at -1.25 dB than at -1.11 dB", () => {
    // Frame loss ratios from the engine at those margins.
    expect(hatchSpacing(5.6e-3)!).toBeLessThan(hatchSpacing(1.0e-3)! * 0.7);
  });
});

describe("hatchMarks", () => {
  const link = { x1: 0, y1: 0, x2: 30, y2: 40 };
  it("puts one mark every spacing along the link", () => {
    expect(hatchMarks(link, 1.2)).toHaveLength(42);
    expect(hatchMarks(link, 0.75).length).toBeGreaterThan(hatchMarks(link, 1.2).length);
  });
  it("slants every mark 45 degrees to the link, centred on it", () => {
    for (const m of hatchMarks(link, 5, 1)) {
      const mx = m.x2 - m.x1;
      const my = m.y2 - m.y1;
      const cos = (mx * 30 + my * 40) / (Math.hypot(mx, my) * 50);
      expect(cos).toBeCloseTo(Math.SQRT1_2, 9);
      const cx = (m.x1 + m.x2) / 2;
      const cy = (m.y1 + m.y2) / 2;
      expect(cx * 40 - cy * 30).toBeCloseTo(0, 9);
    }
  });
  it("draws nothing for a point or a bad spacing", () => {
    expect(hatchMarks({ x1: 1, y1: 1, x2: 1, y2: 1 }, 1)).toEqual([]);
    expect(hatchMarks(link, 0)).toEqual([]);
  });
});

describe("flowTicks", () => {
  // sn6000-static with the elephants workload, from the engine.
  const elephants = { fairFlows: 4, worstLinkFlows: 8.344, imbalance: 1.086, imbalanceStatic: 1.086 };
  it("draws one tick per flow on the worst link and a bracket at the fair share", () => {
    const t = flowTicks(elephants)!;
    expect(t.ticks).toBe(8);
    expect(t.bracket).toBe(4);
    expect(t.more).toBeNull();
    expect(t.inside).toBe(false);
  });
  it("fits inside the bracket once adaptive routing rebalances", () => {
    const t = flowTicks({ ...elephants, imbalance: 0.03 })!;
    expect(t.ticks).toBe(4);
    expect(t.inside).toBe(true);
  });
  it("caps at twelve ticks with a +n label", () => {
    const t = flowTicks({ fairFlows: 448, worstLinkFlows: 491.511, imbalance: 0.0971, imbalanceStatic: 0.0971 })!;
    expect(t.ticks).toBe(12);
    expect(t.flows).toBe(492);
    expect(t.more).toBe("+480");
    expect(t.bracket).toBeCloseTo((12 * 448) / 491.511, 9);
    expect(t.bracket).toBeLessThan(12);
    expect(flowTicks({ fairFlows: 5, worstLinkFlows: 13, imbalance: 1.6, imbalanceStatic: 1.6 }, 12)!.more).toBe("+1");
  });
  it("honours a smaller cap and has nothing to draw without a group", () => {
    expect(flowTicks(elephants, 6)!.ticks).toBe(6);
    expect(flowTicks(elephants, 6)!.more).toBe("+2");
    expect(flowTicks(null)).toBeNull();
    expect(flowTicks({ fairFlows: 0, worstLinkFlows: 0, imbalance: 0, imbalanceStatic: 0 })).toBeNull();
  });
});
