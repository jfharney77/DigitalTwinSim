import assert from "node:assert/strict";
import { test } from "node:test";
import {
  RULER_INSET,
  distinct,
  formatBought,
  formatCounts,
  formatDrain,
  formatHours,
  formatMs,
  formatRate,
  joinBoxes,
  pickMotion,
  rulerSpan,
  waitStartX,
} from "../src/clickGeometry.ts";

// The interval region as backend/app/anatomy.py places it.
const bar = { x: 5, y: 44, w: 59, h: 8 };
const close = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9, `${a} vs ${b}`);

test("the ruler is inset inside the interval box", () => {
  const r = rulerSpan(bar);
  close(r.x0, 5 + RULER_INSET);
  close(r.x1, 64 - RULER_INSET);
  assert.ok(r.y > bar.y && r.y < bar.y + bar.h);
});

test("the worst wait starts at the left report, the average halfway, none at the right", () => {
  const { x0, x1 } = rulerSpan(bar);
  close(waitStartX(bar, 0.25, 0.25), x0);
  close(waitStartX(bar, 0.125, 0.25), (x0 + x1) / 2);
  close(waitStartX(bar, 0, 0.25), x1);
});

test("the average mark is at the middle at every rate, because it is half the interval", () => {
  const { x0, x1 } = rulerSpan(bar);
  for (const hz of [125, 500, 1000, 2000, 4000, 8000]) {
    close(waitStartX(bar, 500 / hz, 1000 / hz), (x0 + x1) / 2);
  }
});

test("a wait outside the interval cannot leave the box", () => {
  const { x0, x1 } = rulerSpan(bar);
  close(waitStartX(bar, 9, 0.25), x0);
  close(waitStartX(bar, -1, 0.25), x1);
  close(waitStartX(bar, 0.1, 0), x1);
});

test("boxes side by side are joined edge to edge, from the first to the second", () => {
  const a = { x: 28, y: 12, w: 16, h: 12 };
  const b = { x: 50, y: 5, w: 14, h: 10 };
  const p = joinBoxes(a, b);
  close(p.x1, 44);
  close(p.x2, 50);
  assert.ok(p.y1 >= a.y && p.y1 <= a.y + a.h);
  assert.ok(p.y2 >= b.y && p.y2 <= b.y + b.h);
  const back = joinBoxes(b, a);
  close(back.x1, 50);
  close(back.x2, 44);
});

test("stacked boxes are joined between their facing edges", () => {
  const cell = { x: 28, y: 30, w: 16, h: 10 };
  const controller = { x: 28, y: 12, w: 16, h: 12 };
  const p = joinBoxes(cell, controller);
  close(p.x1, 36);
  close(p.y1, 30);
  close(p.y2, 24);
});

test("rates read as Hz below a kilohertz and kHz at whole kilohertz", () => {
  assert.equal(formatRate(125), "125 Hz");
  assert.equal(formatRate(500), "500 Hz");
  assert.equal(formatRate(1000), "1 kHz");
  assert.equal(formatRate(8000), "8 kHz");
  assert.equal(formatRate(1500), "1500 Hz");
});

test("milliseconds keep the digits that matter and drop trailing zeros", () => {
  assert.equal(formatMs(0.125), "0.125 ms");
  assert.equal(formatMs(0.0625), "0.0625 ms");
  assert.equal(formatMs(0.25), "0.25 ms");
  assert.equal(formatMs(4), "4 ms");
  assert.equal(formatMs(0), "0 ms");
  assert.equal(formatMs(-0), "0 ms");
  assert.equal(formatMs(-3.5), "-3.5 ms");
});

test("an estimated run time says about, and Dell's does not", () => {
  assert.equal(formatHours(32, false), "32 h");
  assert.equal(formatHours(120, false), "120 h");
  assert.equal(formatHours(16.179775, true), "about 16 h");
  assert.equal(formatHours(606.315789, true), "about 606 h");
});

test("drain, counts and the hero figure", () => {
  assert.equal(formatDrain(3.75), "3.75x");
  assert.equal(formatDrain(0.197917), "0.20x");
  assert.equal(formatCounts(16900), "16,900");
  assert.equal(formatCounts(4225), "4,225");
  assert.equal(formatBought(0.004261364), "4.26 µs per hour");
  assert.equal(formatBought(0), "nothing traded");
});

test("a motion row is looked up, never computed", () => {
  const rows = [
    { dpi: 800, speedIps: 50, countsPerSecond: 40000 },
    { dpi: 26000, speedIps: 650, countsPerSecond: 16900000 },
  ];
  assert.equal(pickMotion(rows, 26000, 650)?.countsPerSecond, 16900000);
  assert.equal(pickMotion(rows, 1600, 650), null);
});

test("distinct keeps first-seen order", () => {
  assert.deepEqual(distinct([800, 800, 1600, 800, 26000, 1600]), [800, 1600, 26000]);
});
