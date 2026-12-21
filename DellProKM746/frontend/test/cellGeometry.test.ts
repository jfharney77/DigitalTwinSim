import assert from "node:assert/strict";
import { test } from "node:test";
import {
  formatDay,
  formatDays,
  formatJoules,
  formatSeconds,
  formatVolts,
  joinBoxes,
  levelBands,
  levelY,
} from "../src/cellGeometry.ts";

// The two bands as backend/app/anatomy.py places them: 10 units per volt.
const top = { x: 47, y: 3, w: 15, h: 17 };
const floor = { x: 47, y: 20, w: 15, h: 10 };
const close = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9, `${a} vs ${b}`);

test("the level is at the top when full, at the seam at the cut-off, at the bottom when empty", () => {
  close(levelY(2.7, 2.7, top, floor), 3);
  close(levelY(1.0, 2.7, top, floor), 20);
  close(levelY(0, 2.7, top, floor), 30);
});

test("the level never leaves the cell", () => {
  close(levelY(3.5, 2.7, top, floor), 3);
  close(levelY(-1, 2.7, top, floor), 30);
  close(levelY(1, 0, top, floor), 30);
});

test("above the cut-off both bands are filled, and the lower one is full", () => {
  const b = levelBands(2.0, 2.7, top, floor);
  close(b.usable.y, 10);
  close(b.usable.h, 10);
  close(b.below.y, 20);
  close(b.below.h, 10);
});

test("at the cut-off the usable band is empty and the floor is full", () => {
  const b = levelBands(1.0, 2.7, top, floor);
  close(b.usable.h, 0);
  close(b.below.h, 10);
});

test("below the cut-off only part of the floor is filled", () => {
  const b = levelBands(0.59, 2.7, top, floor);
  close(b.usable.h, 0);
  close(b.below.y, 30 - 5.9);
  close(b.below.h, 5.9);
});

test("the two filled heights add up to the level's height", () => {
  for (const v of [0, 0.3, 1, 1.7, 2.24, 2.7]) {
    const b = levelBands(v, 2.7, top, floor);
    close(b.usable.h + b.below.h, v * 10);
  }
});

test("boxes side by side are joined edge to edge, from the first to the second", () => {
  const a = { x: 31, y: 10, w: 12, h: 12 };
  const j = joinBoxes(a, floor);
  assert.equal(j.x1, 43);
  assert.equal(j.x2, 47);
  assert.ok(j.y1 >= a.y && j.y1 <= a.y + a.h);
  assert.ok(j.y2 >= floor.y && j.y2 <= floor.y + floor.h);
  const back = joinBoxes(floor, a);
  assert.equal(back.x1, 47);
  assert.equal(back.x2, 43);
});

test("stacked boxes are joined with a vertical line between their facing edges", () => {
  const leak = { x: 47, y: 33, w: 15, h: 7 };
  const j = joinBoxes(floor, leak);
  assert.deepEqual(j, { x1: 54.5, y1: 30, x2: 54.5, y2: 33 });
  const up = joinBoxes(leak, floor);
  assert.deepEqual(up, { x1: 54.5, y1: 33, x2: 54.5, y2: 30 });
});

test("joules, volts, days and seconds are written the way the page states them", () => {
  assert.equal(formatJoules(700.309), "700 J");
  assert.equal(formatJoules(17.425), "17.4 J");
  assert.equal(formatJoules(0), "0 J");
  assert.equal(formatJoules(-0.0000001), "0 J");
  assert.equal(formatJoules(1601.4), "1,601 J");
  assert.equal(formatVolts(2.238343), "2.24 V");
  assert.equal(formatDays(90), "90 days");
  assert.equal(formatDays(2.546), "2.5 days");
  assert.equal(formatDays(0), "none");
  assert.equal(formatSeconds(5), "5 s");
  assert.equal(formatSeconds(25.9), "26 s");
  assert.equal(formatSeconds(221.86), "3.7 min");
  assert.equal(formatSeconds(0), "0 s");
  assert.equal(formatDay(0), "day 0");
  assert.equal(formatDay(90.00006), "day 90");
  assert.equal(formatDay(91.00006), "day 91");
  assert.equal(formatDay(456.0026), "day 456");
});
