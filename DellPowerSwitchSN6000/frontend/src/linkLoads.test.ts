import { describe, expect, it } from "vitest";
import {
  FULL_WIDTH,
  HAIRLINE,
  HOT_COLOUR,
  colourFor,
  demandSentence,
  demandSplit,
  pauseMark,
  pauseMarks,
  pauseSentence,
  splitBar,
  strokeFor,
  toneColour,
} from "./linkLoads";

// The backend's own figures (GET /api/linkloads, steps 6 and 7).
const CONGESTION = {
  "leaf-l1:spine-s1": 40, "leaf-l1:spine-s2": 38,
  "leaf-l2:spine-s1": 98, "leaf-l2:spine-s2": 44,
  "leaf-l3:spine-s1": 39, "leaf-l3:spine-s2": 38,
  "leaf-l4:spine-s1": 40, "leaf-l4:spine-s2": 38,
};
const REROUTE = {
  "leaf-l1:spine-s1": 57, "leaf-l1:spine-s2": 57,
  "leaf-l2:spine-s1": 71, "leaf-l2:spine-s2": 71,
  "leaf-l3:spine-s1": 57, "leaf-l3:spine-s2": 57,
  "leaf-l4:spine-s1": 57, "leaf-l4:spine-s2": 57,
};
const PAUSED = ["leaf-l1:spine-s1", "leaf-l3:spine-s1", "leaf-l4:spine-s1"];

describe("strokeFor", () => {
  it("is today's hairline at no load and the full width at 100 %", () => {
    expect(strokeFor(0)).toEqual({ width: HAIRLINE, tone: 0 });
    expect(strokeFor(100).width).toBeCloseTo(FULL_WIDTH);
    expect(HAIRLINE).toBe(0.25);
  });
  it("draws the survivor under half the hot link's width", () => {
    expect(strokeFor(44).width).toBeLessThan(strokeFor(98).width / 2);
  });
  it("clamps", () => {
    expect(strokeFor(150).tone).toBe(1);
    expect(strokeFor(-5).tone).toBe(0);
  });
  it("is proportional above the hairline", () => {
    expect(strokeFor(50).width).toBeCloseTo(FULL_WIDTH / 2);
    expect(strokeFor(10).width).toBe(HAIRLINE);
  });
  it("keeps the reroute step's eight lines within 15 points of each other", () => {
    const widths = Object.values(REROUTE).map((p) => strokeFor(p).width);
    expect(Math.max(...widths) - Math.min(...widths)).toBeLessThan(0.15 * FULL_WIDTH + 1e-9);
  });
});

describe("colours", () => {
  it("starts at the mesh grey and keeps amber for a saturated link", () => {
    expect(toneColour(0)).toBe("#2b3950");
    expect(colourFor(98)).toBe(HOT_COLOUR);
    expect(colourFor(71)).not.toBe(HOT_COLOUR);
    expect(colourFor(71)).toMatch(/^#[0-9a-f]{6}$/);
  });
});

describe("demandSplit", () => {
  it("returns 98 / 44 then 71 / 71, total 142 both times", () => {
    const hot = demandSplit(CONGESTION, "leaf-l2");
    const after = demandSplit(REROUTE, "leaf-l2");
    expect(hot.parts.map((p) => p.pct)).toEqual([98, 44]);
    expect(after.parts.map((p) => p.pct)).toEqual([71, 71]);
    expect(hot.total).toBe(142);
    expect(after.total).toBe(142);
    expect(hot.parts.map((p) => p.spine)).toEqual(["spine-s1", "spine-s2"]);
  });
  it("is empty before traffic", () => {
    expect(demandSplit({}, "leaf-l2")).toEqual({ parts: [], total: 0 });
  });
});

describe("splitBar", () => {
  it("is the same length on both steps, inside a frame of two links", () => {
    const frame = { x: 28.5, w: 22 };
    const hot = splitBar(demandSplit(CONGESTION, "leaf-l2").parts, frame);
    const after = splitBar(demandSplit(REROUTE, "leaf-l2").parts, frame);
    const length = (segs: { w: number }[]) => segs.reduce((s, g) => s + g.w, 0);
    expect(length(hot)).toBeCloseTo(length(after));
    expect(length(hot)).toBeCloseTo((22 * 142) / 200);
    expect(hot[0].x).toBe(28.5);
    expect(hot[1].x).toBeCloseTo(28.5 + hot[0].w);
    expect(after[0].w).toBeCloseTo(after[1].w);
    expect(length(hot)).toBeLessThan(frame.w);
  });
});

describe("pause marks", () => {
  const line = { x1: 15.5, y1: 24.5, x2: 28.5, y2: 12.5 };
  it("puts two bars 40 % along the line from the leaf, across it", () => {
    const [a, b] = pauseMark(line);
    const mid = (l: typeof a) => ({ x: (l.x1 + l.x2) / 2, y: (l.y1 + l.y2) / 2 });
    const centre = { x: (mid(a).x + mid(b).x) / 2, y: (mid(a).y + mid(b).y) / 2 };
    expect(centre.x).toBeCloseTo(15.5 + 13 * 0.4);
    expect(centre.y).toBeCloseTo(24.5 - 12 * 0.4);
    // Perpendicular to the line.
    const dot = (a.x2 - a.x1) * (line.x2 - line.x1) + (a.y2 - a.y1) * (line.y2 - line.y1);
    expect(dot).toBeCloseTo(0);
    expect(Math.hypot(a.x2 - a.x1, a.y2 - a.y1)).toBeCloseTo(1.8);
  });
  it("marks three links under congestion, none after, and never the hot link", () => {
    const marks = pauseMarks(PAUSED, () => line);
    expect(marks.map((m) => m.link)).toEqual(PAUSED);
    expect(marks.every((m) => m.bars.length === 2)).toBe(true);
    expect(pauseMarks([], () => line)).toEqual([]);
    expect(PAUSED).not.toContain("leaf-l2:spine-s1");
    expect(pauseMarks(PAUSED, () => null)).toEqual([]);
  });
});

describe("text equivalents", () => {
  it("says the split and the paused uplinks in words", () => {
    expect(demandSentence(CONGESTION, "leaf-l2")).toBe(
      "demand 142% of a link: 98% on spine 1, 44% on spine 2",
    );
    expect(demandSentence({}, "leaf-l2")).toBe("");
    expect(pauseSentence(PAUSED)).toBe(
      "senders paused on the uplinks from leaf 1, leaf 3, leaf 4 into spine 1",
    );
    expect(pauseSentence([])).toBe("");
  });
});
