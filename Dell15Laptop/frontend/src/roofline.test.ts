import { describe, expect, it } from "vitest";
import { attainable, domainOf, logUnit, place, polyline } from "./roofline";

const FRAME = { x: 10, y: 5, w: 100, h: 50 };
const POINTS = [1, 2, 4, 8, 16, 24, 32, 48, 64, 128, 256].map((x) => ({
  flopPerByte: x,
  oneChannelGflops: Math.min(1996.8, x * 41.6),
  twoChannelGflops: Math.min(1996.8, x * 83.2),
}));

describe("logUnit", () => {
  it("runs from 0 to 1 and is clamped", () => {
    expect(logUnit(1, 1, 256)).toBe(0);
    expect(logUnit(256, 1, 256)).toBe(1);
    expect(logUnit(16, 1, 256)).toBeCloseTo(0.5, 12);
    expect(logUnit(0.5, 1, 256)).toBe(0);
    expect(logUnit(1000, 1, 256)).toBe(1);
  });
  it("answers 0 for a value or a range it cannot place", () => {
    expect(logUnit(0, 1, 256)).toBe(0);
    expect(logUnit(4, 0, 256)).toBe(0);
    expect(logUnit(4, 8, 8)).toBe(0);
  });
});

describe("place", () => {
  const domain = domainOf(POINTS, 1996.8);
  it("puts the lowest point at the bottom left and never leaves the frame", () => {
    const first = place(1, 41.6, domain, FRAME);
    expect(first.x).toBe(FRAME.x);
    expect(first.y).toBe(FRAME.y + FRAME.h);
    for (const p of POINTS) {
      for (const y of [p.oneChannelGflops, p.twoChannelGflops]) {
        const at = place(p.flopPerByte, y, domain, FRAME);
        expect(at.x).toBeGreaterThanOrEqual(FRAME.x);
        expect(at.x).toBeLessThanOrEqual(FRAME.x + FRAME.w);
        expect(at.y).toBeGreaterThan(FRAME.y);
        expect(at.y).toBeLessThanOrEqual(FRAME.y + FRAME.h);
      }
    }
  });
  it("draws two channels above one until both reach the ceiling", () => {
    for (const p of POINTS) {
      const one = place(p.flopPerByte, p.oneChannelGflops, domain, FRAME);
      const two = place(p.flopPerByte, p.twoChannelGflops, domain, FRAME);
      if (p.flopPerByte < 48) expect(two.y).toBeLessThan(one.y);
      else expect(two.y).toBeCloseTo(one.y, 9);
    }
  });
  it("keeps a doubling the same height anywhere on the slope", () => {
    const gap = (x: number) =>
      place(x, x * 41.6, domain, FRAME).y - place(x, x * 83.2, domain, FRAME).y;
    expect(gap(2)).toBeCloseTo(gap(10), 9);
  });
});

describe("domainOf, polyline, attainable", () => {
  it("leaves headroom above the ceiling", () => {
    const d = domainOf(POINTS, 1996.8);
    expect(d.xMin).toBe(1);
    expect(d.xMax).toBe(256);
    expect(d.yMin).toBe(41.6);
    expect(d.yMax).toBeGreaterThan(1996.8);
  });
  it("writes points an SVG polyline reads", () => {
    expect(polyline([{ x: 1, y: 2 }, { x: 3.456, y: 7.891 }])).toBe("1.00,2.00 3.46,7.89");
  });
  it("takes the lower ceiling", () => {
    expect(attainable(10, 1996.8, 41.6)).toBeCloseTo(416, 9);
    expect(attainable(10, 1996.8, 83.2)).toBeCloseTo(832, 9);
    expect(attainable(64, 1996.8, 41.6)).toBe(1996.8);
  });
});
