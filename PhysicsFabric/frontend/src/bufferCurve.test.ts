import { describe, expect, it } from "vitest";
import {
  CHART_H,
  CHART_W,
  PAD_B,
  PAD_L,
  PAD_R,
  PAD_T,
  alphaLabel,
  crossoverLabel,
  hotPortsForStaticToWin,
  mbY,
  scaleMaxMb,
  sendersLabel,
  seriesPath,
  stopIndex,
  stopX,
  yTicks,
} from "./bufferCurve";
import fixture from "./bufferReport.fixture.json";
import type { BufferReport } from "./types";

// The engine's answer for the SN6000 preset; backend/tests/test_frontend_fixture.py
// keeps this file equal to it.
const report = fixture as BufferReport;

describe("the saved report", () => {
  it("is the table the chart was specified against", () => {
    expect(report.static.firstPause).toBe(9);
    expect(report.dynamic.map((r) => r.alpha)).toEqual([0.25, 0.5, 1, 2, 4, 8]);
    expect(report.dynamic.map((r) => r.firstPause)).toEqual([16, 20, 24, 26, 27, 28]);
    expect(report.dynamic[2].xoffMb).toBe(12.25);
    expect(report.dynamic[2].reserveMb).toBe(12.25);
  });
});

describe("stopX", () => {
  it("spreads the stops evenly inside the plot", () => {
    const n = report.dynamic.length;
    expect(stopX(0, n)).toBe(PAD_L);
    expect(stopX(n - 1, n)).toBe(CHART_W - PAD_R);
    const step = stopX(1, n) - stopX(0, n);
    for (let i = 1; i < n; i += 1) expect(stopX(i, n) - stopX(i - 1, n)).toBeCloseTo(step, 9);
    // Wide enough that two-digit sender counts under each stop do not touch.
    expect(step).toBeGreaterThan(30);
  });
  it("does not divide by zero on one stop", () => {
    expect(stopX(0, 1)).toBe(PAD_L);
  });
});

describe("the MB scale", () => {
  const max = scaleMaxMb(report);
  it("covers every value drawn and ends on a multiple of ten", () => {
    expect(max).toBe(40);
    for (const row of report.dynamic) {
      expect(row.xoffMb).toBeLessThanOrEqual(max);
      expect(row.reserveMb ?? 0).toBeLessThanOrEqual(max);
    }
    expect(yTicks(max)).toEqual([0, 10, 20, 30, 40]);
  });
  it("puts zero on the baseline and the top at the top, and clamps", () => {
    expect(mbY(0, max)).toBe(CHART_H - PAD_B);
    expect(mbY(max, max)).toBe(PAD_T);
    expect(mbY(-5, max)).toBe(CHART_H - PAD_B);
    expect(mbY(1000, max)).toBe(PAD_T);
  });
  it("draws the limit rising and the reserve falling with alpha", () => {
    const limit = report.dynamic.map((r) => mbY(r.xoffMb, max));
    const reserve = report.dynamic.map((r) => mbY(r.reserveMb ?? 0, max));
    for (let i = 1; i < limit.length; i += 1) {
      expect(limit[i]).toBeLessThan(limit[i - 1]);
      expect(reserve[i]).toBeGreaterThan(reserve[i - 1]);
    }
  });
  it("shows the two lines crossing at alpha 1, where limit and reserve are equal", () => {
    expect(mbY(report.dynamic[2].xoffMb, max)).toBe(mbY(report.dynamic[2].reserveMb ?? 0, max));
  });
});

describe("seriesPath", () => {
  it("has one point per stop and starts with a move", () => {
    const d = seriesPath(report.dynamic.map((r) => r.xoffMb), scaleMaxMb(report));
    expect(d.startsWith("M30.0,")).toBe(true);
    expect(d.split(" ").length).toBe(report.dynamic.length);
    expect(d).not.toContain("NaN");
  });
});

describe("stopIndex", () => {
  it("finds each stop and the nearest one in between", () => {
    report.dynamic.forEach((row, i) => expect(stopIndex(report.dynamic, row.alpha ?? 1)).toBe(i));
    expect(stopIndex(report.dynamic, 1.3)).toBe(2);
    expect(stopIndex(report.dynamic, 3.5)).toBe(4);
    expect(stopIndex(report.dynamic, 100)).toBe(report.dynamic.length - 1);
  });
});

describe("labels", () => {
  it("writes alpha compactly", () => {
    expect(alphaLabel(0.25)).toBe(".25");
    expect(alphaLabel(0.5)).toBe(".5");
    expect(alphaLabel(8)).toBe("8");
  });
  it("writes the crossover whole when it is whole", () => {
    expect(crossoverLabel(19)).toBe("19");
    expect(crossoverLabel(19.875)).toBe("19.88");
  });
  it("says when no sender count pauses", () => {
    expect(sendersLabel(24, 64)).toBe("24");
    expect(sendersLabel(null, 64)).toBe(">64");
  });
  it("turns P - 1/alpha into a whole number of hot ports", () => {
    // alpha 1 on 20 ports: 19, so static wins only with all 20 hot.
    expect(hotPortsForStaticToWin(report.dynamic[2].crossoverPorts ?? 0)).toBe(20);
    // alpha 0.25: 16, so from 17 hot ports.
    expect(hotPortsForStaticToWin(report.dynamic[0].crossoverPorts ?? 0)).toBe(17);
    // alpha 8: 19.875, so only with all 20.
    expect(hotPortsForStaticToWin(report.dynamic[5].crossoverPorts ?? 0)).toBe(20);
  });
});
