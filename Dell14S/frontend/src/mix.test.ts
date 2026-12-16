import { describe, expect, it } from "vitest";
import {
  EQUAL_THIRDS,
  energyShares,
  mixHours,
  productivityRange,
  setShare,
  WORKLOADS,
} from "./mix";
import type { MixRow } from "./types";

// Dell's six claim hours, as GET /api/mix serves them for "Dell's figures only".
const rows = (productivity: number, streaming: number, video: number): MixRow[] =>
  Object.entries({ productivity, streaming, video }).map(([workload, hours]) => ({
    workload: workload as MixRow["workload"],
    hours,
    watts: 70 / hours,
    basis: "dell-claim",
    processor: "",
    testedOn: "",
  }));
const s14 = rows(24, 18, 39);
const s16 = rows(14, 26, 29);

describe("mix", () => {
  it("returns Dell's hours exactly for one workload", () => {
    for (const set of [s14, s16]) {
      for (const w of WORKLOADS) {
        const only = setShare(EQUAL_THIRDS, w, 1);
        expect(mixHours(set, only)).toBe(set.find((r) => r.workload === w)!.hours);
      }
    }
  });
  it("gives 24.4 and 20.8 hours for equal thirds", () => {
    expect(mixHours(s14, EQUAL_THIRDS)).toBeCloseTo(24.4, 1);
    expect(mixHours(s16, EQUAL_THIRDS)).toBeCloseTo(20.8, 1);
  });
  it("keeps the shares adding to one and the energy too", () => {
    const moved = setShare(EQUAL_THIRDS, "streaming", 0.4);
    expect(moved.productivity).toBeCloseTo(0.3, 9);
    expect(moved.video).toBeCloseTo(0.3, 9);
    const fromOneWorkload = setShare(setShare(EQUAL_THIRDS, "video", 1), "video", 0.4);
    expect(fromOneWorkload.productivity).toBeCloseTo(0.3, 9);
    expect(fromOneWorkload.streaming).toBeCloseTo(0.3, 9);
    const energy = energyShares(s14, moved);
    expect(WORKLOADS.reduce((a, w) => a + energy[w], 0)).toBeCloseTo(1, 9);
  });
  it("answers a need as the backend does", () => {
    expect(productivityRange(s16, 70, 24, 0.5)![1]).toBeCloseTo(0.149, 3);
    const [low, high] = productivityRange(s14, 70, 20, 1)!;
    expect(high).toBe(1);
    expect(low).toBeGreaterThan(0);
    expect(productivityRange(s16, 70, 40, 0.5)).toBeNull();
  });
});
