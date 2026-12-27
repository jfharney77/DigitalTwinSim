import { describe, expect, it } from "vitest";
import { lagDescription, lagSummary, lagWires, wirePitch } from "./lagWires";

const LINK = { x1: 30, y1: 12.5, x2: 18, y2: 24.5 };

describe("wirePitch", () => {
  it("is zero for a single link and half a unit for a pair", () => {
    expect(wirePitch(1)).toBe(0);
    expect(wirePitch(2)).toBe(0.5);
  });
  it("keeps eight wires inside 1.75 units", () => {
    for (let m = 2; m <= 8; m++) {
      expect(wirePitch(m) * (m - 1)).toBeLessThanOrEqual(1.75 + 1e-9);
      expect(wirePitch(m)).toBeGreaterThan(0.2);
    }
  });
});

describe("lagWires", () => {
  it("draws one segment a member, parallel and centred on the link", () => {
    const wires = lagWires(LINK, 2, [0], [0]);
    expect(wires.map((w) => w.member)).toEqual([0, 1]);
    const [a, b] = wires;
    // Parallel: same direction as the link.
    for (const w of wires) {
      expect(w.seg.x2 - w.seg.x1).toBeCloseTo(LINK.x2 - LINK.x1, 9);
      expect(w.seg.y2 - w.seg.y1).toBeCloseTo(LINK.y2 - LINK.y1, 9);
    }
    // Centred: the two offsets cancel.
    expect((a.seg.x1 + b.seg.x1) / 2).toBeCloseTo(LINK.x1, 9);
    expect((a.seg.y2 + b.seg.y2) / 2).toBeCloseTo(LINK.y2, 9);
    // Half a unit apart, measured across the link.
    expect(Math.hypot(a.seg.x1 - b.seg.x1, a.seg.y1 - b.seg.y1)).toBeCloseTo(0.5, 9);
  });
  it("marks a wire dark only when no flow takes it either way", () => {
    expect(lagWires(LINK, 2, [0], [0]).map((w) => w.state)).toEqual(["lit", "dark"]);
    expect(lagWires(LINK, 2, [1], [1]).map((w) => w.state)).toEqual(["dark", "lit"]);
    expect(lagWires(LINK, 2, [0], [0, 1]).map((w) => w.state)).toEqual(["lit", "one-way"]);
    expect(lagWires(LINK, 2, [0, 1], [0, 1]).map((w) => w.state)).toEqual(["lit", "lit"]);
    expect(lagWires(LINK, 4, [0], [0]).filter((w) => w.state === "dark")).toHaveLength(3);
  });
  it("survives a single member, missing lists and a zero-length link", () => {
    const one = lagWires(LINK, 1, [0], [0]);
    expect(one).toHaveLength(1);
    expect(one[0].seg).toEqual(LINK);
    expect(lagWires(LINK, 2, null, undefined).every((w) => w.state === "dark")).toBe(true);
    const flat = lagWires({ x1: 5, y1: 5, x2: 5, y2: 5 }, 2, [0, 1], [0, 1]);
    expect(flat.every((w) => Number.isFinite(w.seg.x1) && Number.isFinite(w.seg.y1))).toBe(true);
  });
});

describe("lagSummary", () => {
  const polarized = {
    lagMembers: 2, linksPerGroup: 8,
    litMembers: [[0], [1], [0], [1]], downlinkLitMembers: [[0], [1], [0], [1]],
  };
  it("is null without a LAG", () => {
    expect(lagSummary(null)).toBeNull();
    expect(lagSummary({ linksPerGroup: 4 })).toBeNull();
    expect(lagSummary({ lagMembers: 1, linksPerGroup: 4 })).toBeNull();
  });
  it("counts four of eight on the polarized preset", () => {
    expect(lagSummary(polarized)).toEqual({ members: 2, wires: 8, reachedUp: 4, reachedDown: 4, dark: 4 });
    expect(lagDescription(lagSummary(polarized))).toContain("reaches 4 of them; 4 carry no flow");
  });
  it("counts no dark wire when the two directions differ", () => {
    const s = lagSummary({ ...polarized, downlinkLitMembers: [[0, 1], [0, 1], [0, 1], [0, 1]] });
    expect(s).toEqual({ members: 2, wires: 8, reachedUp: 4, reachedDown: 8, dark: 0 });
    expect(lagDescription(s)).toContain("4 going up, 8 coming down");
  });
  it("says all of them when the hash is independent", () => {
    const all = [[0, 1], [0, 1], [0, 1]];
    const s = lagSummary({ lagMembers: 2, linksPerGroup: 6, litMembers: all, downlinkLitMembers: all });
    expect(s?.dark).toBe(0);
    expect(lagDescription(s)).toBe("Each spine link is a LAG of 2 wires, 6 per leaf. All of them carry flows.");
    expect(lagDescription(null)).toBe("");
  });
});
