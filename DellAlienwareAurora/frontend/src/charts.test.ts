import { describe, expect, it } from "vitest";
import {
  BAR_MAX_W, budgetBar, efficiencyChart, envelopeChart, linear, logarithmic, path, rateCell, rateText, spread,
} from "./charts";
// Saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import buildsJson from "./fixtures/builds.json";
import curveJson from "./fixtures/curve.json";
import supplyJson from "./fixtures/supply.json";
import traceJson from "./fixtures/trace.json";
import type { BudgetState, BuildRow, CurvePoint, SupplyResponse } from "./types";

const trace = traceJson as unknown as BudgetState[];
const builds = buildsJson as unknown as BuildRow[];
const curve = curveJson as unknown as CurvePoint[];
const supply = supplyJson as unknown as SupplyResponse;
const BOX = { x: 100, y: 10, w: 700, h: 200 };
const at = (phase: string) => trace.find((s) => s.phase === phase)!;

describe("scales", () => {
  it("map the ends of the range to the ends of the box", () => {
    const lin = linear(0, 25, 100, 500);
    expect([lin(0), lin(12.5), lin(25)]).toEqual([100, 300, 500]);
    const log = logarithmic(0.1, 100, 0, 300);
    expect([log(0.1), log(1), log(10), log(100)].map(Math.round)).toEqual([0, 100, 200, 300]);
    expect(path([{ x: 1, y: 2 }, { x: 3.04, y: 4.06 }])).toBe("M1 2 L3 4.1");
  });
  it("spread labels without changing their order or leaving the box", () => {
    expect(spread([50, 52, 53, 120], 11, 10, 200)).toEqual([50, 61, 72, 120]);
    expect(spread([195, 196, 199], 11, 10, 200)).toEqual([178, 189, 200]);
  });
});

describe("the budget bar", () => {
  it("closes on the rating on every step of the trace", () => {
    expect(BAR_MAX_W).toBe(BOX.w); // one unit a watt in this box
    for (const s of trace) {
      const bar = budgetBar(s, s.psuRatedWatts, 600, BOX);
      const sum = bar.segments.reduce((n, seg) => n + seg.watts, 0);
      expect(sum).toBe(500);
      expect(bar.dcLoadWatts).toBe(s.dcLoadWatts);
      expect(bar.headroomWatts).toBe(s.headroomWatts);
      expect(bar.segments.some((seg) => seg.id === "over")).toBe(false);
      // Segments touch: each starts where the one before ends.
      bar.segments.reduce((x, seg) => {
        expect(seg.x).toBeCloseTo(x, 5);
        return seg.x + seg.w;
      }, BOX.x);
      const last = bar.segments[bar.segments.length - 1];
      expect(last.x + last.w).toBeCloseTo(bar.ratedX, 5);
    }
  });
  it("draws both limits as 182 + 20 + 180 + 40 and 78 left", () => {
    const bar = budgetBar(at("both-limits"), 500, 600, BOX);
    expect(bar.segments.map((s) => [s.id, s.watts])).toEqual([
      ["cpu", 182], ["vrm", 20], ["gpu", 180], ["rest", 40], ["headroom", 78],
    ]);
    expect([bar.ratedX, bar.nvidiaX]).toEqual([600, 700]);
  });
  it("leaves out a term that is zero and gives the whole rating to headroom when off", () => {
    expect(budgetBar(at("off"), 500, 600, BOX).segments).toEqual([{ id: "headroom", x: 100, w: 500, watts: 500 }]);
    expect(budgetBar(at("standby"), 500, 600, BOX).segments.map((s) => s.id)).toEqual(["rest", "headroom"]);
  });
  it("marks the part of a build past the rating and draws no headroom", () => {
    const big = builds.find((b) => b.id === "265f-5080")!;
    const bar = budgetBar(
      { cpuPackageWatts: big.cpuMaxWatts, vrmLossWatts: big.cpuRailWatts - big.cpuMaxWatts, gpuWatts: big.cardWatts, restWatts: big.restWatts },
      500, big.nvidiaRequiredWatts, BOX,
    );
    expect(bar.dcLoadWatts).toBe(big.dcLoadWatts);
    expect(bar.headroomWatts).toBe(big.headroomOnSupplyWatts);
    expect(bar.segments.map((s) => s.id)).toEqual(["cpu", "vrm", "gpu", "rest", "over"]);
    const over = bar.segments[4];
    expect([over.x, over.w, over.watts]).toEqual([600, 102, 102]);
  });
});

describe("the efficiency curve", () => {
  const box = { x: 40, y: 10, w: 200, h: 80 };
  it("passes through the three certified points and rides the trace's step", () => {
    const s = at("both-limits");
    const chart = efficiencyChart(curve, s.loadPercent, s.efficiencyPercent, box);
    expect(chart.certified.map((m) => m.label)).toEqual(["90%", "92%", "89%"]);
    expect(chart.certified.map((m) => m.x)).toEqual([80, 140, 240]);
    // 50 % load is the peak of the line.
    expect(Math.min(...chart.certified.map((m) => m.y))).toBe(chart.certified[1].y);
    // The step lies between the 50 % and 100 % points, on the line.
    const [mid, end] = [chart.certified[1], chart.certified[2]];
    const t = (chart.point.x - mid.x) / (end.x - mid.x);
    expect(chart.point.y).toBeCloseTo(mid.y + t * (end.y - mid.y), 0);
    expect(chart.line.startsWith("M40 ")).toBe(true);
  });
  it("holds the point on the flat part below 20% load", () => {
    const s = at("desktop");
    const chart = efficiencyChart(curve, s.loadPercent, s.efficiencyPercent, box);
    expect(chart.point.y).toBe(chart.certified[0].y);
  });
});

describe("the tolerance envelope", () => {
  const BOXE = { x: 100, y: 10, w: 400, h: 200 };
  const option = supply.options.find((o) => o.id === "platinum-500")!;
  const env = option.envelopes.find((e) => e.loadId === "both-limits")!;
  const chart = envelopeChart(env, BOXE);
  it("keeps the card's ceiling under what the supply tolerates", () => {
    expect(chart.crosses).toBe(false);
    expect(chart.toleranceLabel.label).toBe("Trips above this (128.3%)");
  });
  it("marks the four excursions of Intel's lower column", () => {
    expect(chart.intel.map((m) => m.label)).toEqual(["110%", "135%", "145%", "150%"]);
  });
  it("keeps every dot and label inside the plot", () => {
    for (const d of chart.dots) {
      expect(d.x).toBeGreaterThanOrEqual(BOXE.x);
      expect(d.x).toBeLessThanOrEqual(BOXE.x + BOXE.w);
      expect(d.y).toBeGreaterThanOrEqual(BOXE.y);
      expect(d.y).toBeLessThanOrEqual(BOXE.y + BOXE.h);
    }
    expect(Math.abs(chart.toleranceLabel.y - chart.cardLabel.y)).toBeGreaterThanOrEqual(12);
  });
});

describe("wording", () => {
  it("states a rate the way a reader weighs it", () => {
    expect(rateText(0)).toBe("none");
    expect(rateText(0.45)).toBe("1 in 2.2 hours");
    expect(rateText(0.0533)).toBe("1 in 19 hours");
    expect(rateText(5.65e-4)).toBe("1 in 1,800 hours");
    expect(rateText(27)).toBe("27 an hour");
    expect(rateCell(0)).toBe("0");
    expect(rateCell(0.152)).toBe("0.15");
    expect(rateCell(9.62)).toBe("9.6");
    expect(rateCell(1.1e-3)).toBe("1e\u22123");
  });
});
