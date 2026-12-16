import { describe, expect, it } from "vitest";
import rows from "./fixtures/staircase.json";
import { axis, scale, steps } from "./staircase";

// The rows are the engine's own trace; backend/tests/test_staircase.py keeps
// the fixture equal to it.
const { minC, maxC } = axis(rows, rows[0]);
const at = (phase: string) => rows.find((r) => r.phase === phase)!;
const heights = (phase: string) =>
  Object.fromEntries(steps(at(phase), minC).map((s) => [s.id, s.heightK]));

describe("staircase", () => {
  it("reproduces the chain on each pump-on step", () => {
    expect(heights("boot")).toEqual({ outside: 0, sun: 0, loop: 85, plate: 8.8, headroom: 41.2 });
    expect(heights("onair")).toEqual({ outside: 0, sun: 0, loop: 85, plate: 13.6, headroom: 36.4 });
    expect(heights("load")).toEqual({ outside: 60, sun: 0, loop: 25, plate: 19.2, headroom: 30.8 });
    expect(heights("hotday")).toEqual({ outside: 86, sun: 3.2, loop: 19.5, plate: 19.2, headroom: 7.1 });
    expect(heights("evening")).toEqual({ outside: 70, sun: 0, loop: 19.5, plate: 19.2, headroom: 26.3 });
  });

  it("sums to silicon minus ambient, and each step starts where the last ended", () => {
    for (const r of rows.filter((x) => x.pumpPercent > 0)) {
      const s = steps(r, minC);
      const rise = s.slice(1, 4).reduce((n, x) => n + x.heightK, 0);
      expect(rise).toBeCloseTo(r.siliconC - r.ambientC, 5);
      for (let i = 1; i < s.length; i++) {
        expect(s[i].fromC).toBeCloseTo(s[i - 1].fromC + s[i - 1].heightK, 5);
      }
      expect(s[4].fromC + s[4].heightK).toBeCloseTo(r.limitC, 5);
    }
  });

  it("draws one lump while the pump is off", () => {
    expect(steps(at("standby"), minC).map((s) => s.id)).toEqual(["lump", "headroom"]);
  });

  it("has its smallest gap on the hot afternoon", () => {
    const gaps = rows.map((r) => r.headroomC);
    expect(Math.min(...gaps)).toBe(at("hotday").headroomC);
  });

  it("maps the axis onto the strip, hottest at the top", () => {
    const y = scale(minC, maxC, 300);
    expect(y(maxC)).toBe(0);
    expect(y(minC)).toBe(300);
    expect(y(rows[0].limitC)).toBeGreaterThan(0);
  });
});
