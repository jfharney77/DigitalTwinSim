import { describe, expect, it } from "vitest";
import { ACTION_LABEL, CAUSE_LABEL, db, firstToRead, percent, sparkDescription, sparkPath } from "./laneHealth";
import type { LaneHealth } from "./types";

function lane(id: string, cause: LaneHealth["verdict"]["cause"], action: LaneHealth["verdict"]["action"],
              bias: LaneHealth["trends"]["bias"] = "flat", rise = 0.9): LaneHealth {
  return {
    id, label: `l0-s0 ${id}`, portTempC: 55, ageDays: 380,
    last: { tHours: 0, moduleTempC: 55, biasMa: 40, txDbm: 1, rxFarDbm: -1, marginFarDb: 1.5 },
    trends: { bias, tx: "flat", rx: "flat", margin: "flat", biasRisePct: rise, txChangeDb: 0, rxChangeDb: 0, marginChangeDb: 0 },
    fit: { t0EffK: 60, sigmaCorr: 0.002, aRate: 0.001, mExp: 0.5, mFitted: true, curvatureZ: 0, headroomUsed: 0.1, pCeiling30d: 0 },
    verdict: { cause, action, evidence: [], explanation: "", daysToFail: null, pFailBeforeWindow: null, pFailBeforeFollowing: null },
    biasTracePct: [0, 1],
  };
}

describe("sparkPath", () => {
  it("starts at the left pad and ends at the right", () => {
    const d = sparkPath([0, 5, 10], 100, 20);
    expect(d.startsWith("M2.0,")).toBe(true);
    expect(d.endsWith("L98.0,2.0")).toBe(true);
  });
  it("draws a flat lane flat, not as its noise", () => {
    const ys = sparkPath([1.0, 1.2, 0.9, 1.1], 100, 20).split(" ").map((p) => +p.split(",")[1]);
    expect(Math.max(...ys) - Math.min(...ys)).toBeLessThan(1.5);
  });
  it("uses the whole height for a lane that moves more than the floor", () => {
    const ys = sparkPath([0, 20], 100, 20).split(" ").map((p) => +p.split(",")[1]);
    expect(ys).toEqual([18, 2]);
  });
  it("is empty for fewer than two points", () => {
    expect(sparkPath([1], 100, 20)).toBe("");
  });
});

describe("firstToRead", () => {
  it("opens on the lane that asks for a swap", () => {
    const lanes = [lane("a", "healthy", "none"), lane("b", "wearing", "watch"), lane("c", "rapid", "swap_next_window")];
    expect(firstToRead(lanes)).toBe("c");
  });
  it("falls back to the first lane that is not healthy, then to the first", () => {
    expect(firstToRead([lane("a", "healthy", "none"), lane("b", "path_loss", "clean")])).toBe("b");
    expect(firstToRead([lane("a", "healthy", "none")])).toBe("a");
    expect(firstToRead([])).toBeNull();
  });
});

describe("wording", () => {
  it("has a label for every cause and action", () => {
    expect(Object.keys(CAUSE_LABEL)).toHaveLength(7);
    expect(Object.keys(ACTION_LABEL)).toHaveLength(5);
    expect(ACTION_LABEL.clean).not.toMatch(/swap/);
  });
  it("describes the sparkline's shape in words", () => {
    expect(sparkDescription(lane("c", "rapid", "swap_next_window", "curving", 4.7))).toBe(
      "Corrected laser bias on l0-s0 c: up 4.7% over the record and bends upward.");
    expect(sparkDescription(lane("a", "healthy", "none"))).toMatch(/stays flat/);
  });
  it("never prints a negative zero", () => {
    expect(db(-0.002)).toBe("0.00");
    expect(db(-0.104)).toBe("-0.10");
    expect(db(0.006)).toBe("0.01");
  });
  it("prints probabilities without false precision", () => {
    expect(percent(null)).toBe("n/a");
    expect(percent(0)).toBe("0%");
    expect(percent(0.0009)).toBe("under 0.1%");
    expect(percent(0.05)).toBe("5.0%");
    expect(percent(1)).toBe("100%");
  });
});
