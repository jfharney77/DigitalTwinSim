import { describe, expect, it } from "vitest";
import {
  DEFAULT_CHOICE,
  choiceFromHash,
  choiceToHash,
  curveKey,
  curvePoints,
  dominantLabel,
  percentLabel,
  pickCase,
  skewTail,
  tailPoints,
  usLabel,
  xLog,
  yLogP,
} from "./spray";
import type { SprayCase, SprayStep } from "./types";

// Figures served by GET /api/spray (healthy step 6, gray-link step 2).
const kase = (over: Partial<SprayCase>): SprayCase => ({
  policy: "gbn", timeout: "none", windowMax: 0, pauseUs: 0, timeoutUs: 0,
  goodput: 0.59246, spuriousRetxPerSec: null, goodputAll: 0.59246,
  fabricTbps: 17, collectiveMs: 205, windowNeeded: null, bitmapBytes: null,
  bandwidthUs: 7.3222, recoveryUs: 0, dominant: "bandwidth", ...over,
});
const step = (over: Partial<SprayStep>): SprayStep => ({
  step: 6, phase: "congestion", sprayed: true, reason: "",
  slowLink: "leaf-l2:spine-s1", fastLink: "leaf-l2:spine-s2",
  slowLoadPercent: 98, fastLoadPercent: 44, pauseRateHz: 40, lossRatio: 0,
  tailPrefactor: 0.9715, tailMeanUs: 1.0325,
  skew: [], heavyStrictUs: 11.931, bestTimeoutGbnUs: 69, bestTimeoutSrUs: 64,
  cases: [], custom: null, curve: [], ...over,
});

describe("pickCase", () => {
  const blind = step({
    cases: [
      kase({}),
      kase({ timeout: "fixed", timeoutUs: 11.858, goodput: 0.30462, fabricTbps: 9 }),
      kase({ policy: "sr", windowMax: 244, goodput: 0.99444, fabricTbps: 29 }),
      kase({ policy: "sr", windowMax: 512, timeout: "fixed", pauseUs: 5, goodput: 0.97 }),
    ],
  });
  it("finds the trace's own case by default", () => {
    expect(pickCase(blind, DEFAULT_CHOICE)?.fabricTbps).toBe(17);
  });
  it("ignores the window cap under go-back-N and uses it under selective repeat", () => {
    expect(pickCase(blind, { ...DEFAULT_CHOICE, windowMax: 512, timeout: "fixed" })?.fabricTbps).toBe(9);
    expect(pickCase(blind, { policy: "sr", timeout: "none", windowMax: 244, pauseUs: 0 })?.fabricTbps).toBe(29);
    expect(pickCase(blind, { policy: "sr", timeout: "fixed", windowMax: 512, pauseUs: 5 })?.goodput).toBe(0.97);
  });
  it("is null where nothing is sprayed or the case is missing", () => {
    expect(pickCase(step({ sprayed: false }), DEFAULT_CHOICE)).toBeNull();
    expect(pickCase(undefined, DEFAULT_CHOICE)).toBeNull();
    expect(pickCase(blind, { policy: "sr", timeout: "auto", windowMax: 1024, pauseUs: 0 })).toBeNull();
  });
});

describe("hash", () => {
  it("round-trips a choice and falls back to the default", () => {
    const c = { policy: "sr" as const, timeout: "fixed" as const, windowMax: 512, pauseUs: 5 };
    expect(choiceFromHash(`#scenario=gray-link&${choiceToHash(c)}`)).toEqual(c);
    expect(choiceFromHash("#scenario=gray-link")).toEqual(DEFAULT_CHOICE);
    expect(choiceFromHash("#spray=gbn-fixed")).toEqual({ ...DEFAULT_CHOICE, timeout: "fixed" });
    expect(choiceFromHash("#spray=sr-auto-1024-41.94").pauseUs).toBe(41.94);
  });
});

describe("skewTail", () => {
  const hot = step({});
  it("crosses 1e-5 at the served timeout", () => {
    expect(skewTail(hot, 11.858, 0) / 1e-5).toBeCloseTo(1, 2);
    expect(skewTail(hot, 7.1026, 0) / 1e-3).toBeCloseTo(1, 2);
  });
  it("adds the paused share of time while the pause is longer than t", () => {
    expect(skewTail(hot, 20, 41.94) - skewTail(hot, 20, 0)).toBeCloseTo(40 * 21.94e-6, 9);
    expect(skewTail(hot, 45, 41.94)).toBe(skewTail(hot, 45, 0));
  });
  it("falls as t grows and never passes 1", () => {
    expect(skewTail(hot, 0, 0)).toBeLessThanOrEqual(1);
    expect(skewTail(hot, 5, 0)).toBeLessThan(skewTail(hot, 1, 0));
  });
});

describe("chart geometry", () => {
  it("maps 0.05 to 50 µs across the width on a log axis", () => {
    expect(xLog(0.05, 300)).toBe(0);
    expect(xLog(50, 300)).toBeCloseTo(300);
    expect(xLog(Math.sqrt(0.05 * 50), 300)).toBeCloseTo(150);
    expect(xLog(0, 300)).toBe(0);
  });
  it("maps 1 to the top and 1e-7 to the bottom", () => {
    expect(yLogP(1, 70)).toBeCloseTo(0);
    expect(yLogP(1e-7, 70)).toBeCloseTo(70);
    expect(yLogP(0, 70)).toBeCloseTo(70);
  });
  it("draws a tail that only goes down, and a curve point for every served point", () => {
    const pts = tailPoints(step({}), 0, 300, 70);
    for (let i = 1; i < pts.length; i++) expect(pts[i][1]).toBeGreaterThanOrEqual(pts[i - 1][1] - 1e-9);
    const curve = [
      { timeoutUs: 0.05, gbn: 0.173, sr244: 0.96, sr512: 0.96, sr1024: 0.96 },
      { timeoutUs: 50, gbn: 0.1, sr244: 0.25, sr512: 0.4, sr1024: 0.7 },
    ];
    const line = curvePoints(step({ curve }), "gbn", 300, 70);
    expect(line).toHaveLength(2);
    expect(line[0][1]).toBeCloseTo((1 - 0.173) * 70);
    expect(curveKey({ ...DEFAULT_CHOICE, policy: "sr", windowMax: 512 })).toBe("sr512");
    expect(curveKey(DEFAULT_CHOICE)).toBe("gbn");
  });
});

describe("labels", () => {
  it("formats microseconds and shares", () => {
    expect(usLabel(11.858)).toBe("11.9 µs");
    expect(usLabel(0.28166)).toBe("0.28 µs");
    expect(usLabel(0)).toBe("0 µs");
    expect(usLabel(null)).toBe("—");
    expect(percentLabel(0.59246)).toBe("59.2%");
    expect(percentLabel(1)).toBe("100%");
  });
  it("names what dominates for each policy", () => {
    expect(dominantLabel(kase({ dominant: "recovery" }))).toContain("reorder wait");
    expect(dominantLabel(kase({ policy: "sr", dominant: "recovery" }))).toContain("not bandwidth");
    expect(dominantLabel(kase({ dominant: "neither" }))).toContain("no loss");
  });
});
