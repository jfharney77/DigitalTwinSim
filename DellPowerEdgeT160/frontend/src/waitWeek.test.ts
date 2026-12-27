import { describe, expect, it } from "vitest";
import { axisTop, hoursWithin, levelY, sawtooth, toPath } from "./waitWeek";

// The next-business-day calendar of backend/app/odds.py, written out again:
// cut-off 17:00 and a part at 13:00 on the working day after the request day.
function nbd(hour: number): number {
  const day = Math.floor(hour / 24);
  const h = hour % 24;
  const working = (d: number) => d % 7 < 5;
  const next = (d: number) => {
    let n = d + 1;
    while (!working(n)) n += 1;
    return n;
  };
  const request = working(day) && h < 17 ? day : next(day);
  return next(request) * 24 + 13 - hour;
}
const WEEK = Array.from({ length: 168 }, (_, h) => nbd(h));
const ON_SITE = Array.from({ length: 168 }, (_, hour) => {
  const day = Math.floor(hour / 24);
  const h = hour % 24;
  if (day < 5 && h >= 8 && h < 17) return 0;
  let t = hour;
  while (!(Math.floor(t / 24) % 7 < 5 && t % 24 === 8)) t += 1;
  return t - hour;
});

describe("the week's wait chart", () => {
  it("has the calendar's corners", () => {
    expect(WEEK[14]).toBe(23);
    expect(Math.max(...WEEK)).toBe(92);
    expect(WEEK[3 * 24 + 17]).toBe(92);
    expect(WEEK[4 * 24 + 17]).toBe(92);
    expect(ON_SITE[4 * 24 + 17]).toBe(63);
  });
  it("draws two points an hour inside the box", () => {
    const pts = sawtooth(WEEK, 168, 60, axisTop(WEEK));
    expect(pts).toHaveLength(336);
    for (const p of pts) {
      expect(p.x).toBeGreaterThanOrEqual(0);
      expect(p.x).toBeLessThanOrEqual(168);
      expect(p.y).toBeGreaterThanOrEqual(0);
      expect(p.y).toBeLessThanOrEqual(60);
    }
    expect(pts[0].x).toBe(0);
    expect(pts[335].x).toBe(168);
  });
  it("falls an hour in each hour and jumps at the cut-off", () => {
    const top = 96;
    const pts = sawtooth(WEEK, 168, 96, top);
    // Monday 14:00 to 15:00: 23 h down to 22 h.
    expect(pts[28].y).toBeCloseTo(96 - 23);
    expect(pts[29].y).toBeCloseTo(96 - 22);
    // Monday 17:00 jumps from 20 h to 44 h.
    expect(pts[33].y).toBeCloseTo(96 - 20);
    expect(pts[34].y).toBeCloseTo(96 - 44);
  });
  it("keeps a zero wait at zero through office hours", () => {
    const pts = sawtooth(ON_SITE, 168, 96, 96);
    expect(pts[2 * 9].y).toBe(96);
    expect(pts[2 * 9 + 1].y).toBe(96);
    // 07:00 on Monday is an hour from opening and ends at zero.
    expect(pts[14].y).toBeCloseTo(95);
    expect(pts[15].y).toBe(96);
  });
  it("rounds the axis up to a whole day", () => {
    expect(axisTop(WEEK)).toBe(96);
    expect(axisTop(ON_SITE)).toBe(72);
    expect(axisTop([])).toBe(24);
    expect(levelY(24, 96, 96)).toBe(72);
  });
  it("finds the twelve hours that wait 23 hours or less", () => {
    // Faults at 14:00, 15:00 and 16:00, Monday to Thursday.
    expect(hoursWithin(WEEK, 23)).toEqual([14, 15, 16, 38, 39, 40, 62, 63, 64, 86, 87, 88]);
  });
  it("writes a path and copes with nothing", () => {
    expect(toPath([{ x: 0, y: 1 }, { x: 2, y: 3.456 }])).toBe("M0.00 1.00 L2.00 3.46");
    expect(sawtooth([], 10, 10, 10)).toEqual([]);
    expect(toPath([])).toBe("");
  });
});
