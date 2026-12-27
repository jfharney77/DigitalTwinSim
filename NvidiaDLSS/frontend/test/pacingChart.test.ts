// DCI-353: the pacing charts' drawing helpers, on the figures
// backend/tests/test_pacing.py pins.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  fmtDifference,
  fmtMs,
  fmtPair,
  fmtShare,
  linePath,
  niceMax,
  ticks,
  xAt,
  yAt,
} from "../src/pacingChart.ts";

const BOX = { left: 10, top: 5, width: 80, height: 40 };

test("the axis top is the next 1, 2 or 5 above the largest value", () => {
  assert.equal(niceMax([16.87, 23.21, 33.03, 46.13, 61.93]), 100);
  assert.equal(niceMax([0, 2.15, 8.3, 17.32, 27.89]), 50);
  assert.equal(niceMax([0.2]), 0.2);
  assert.equal(niceMax([20]), 20);
  assert.equal(niceMax([]), 1);
  assert.equal(niceMax([0, 0]), 1);
});

test("zero sits on the baseline and the top value on the top edge", () => {
  assert.equal(yAt(0, 50, BOX), 45);
  assert.equal(yAt(50, 50, BOX), 5);
  assert.equal(xAt(0, 0.2, BOX), 10);
  assert.equal(xAt(0.2, 0.2, BOX), 90);
  assert.equal(xAt(0.1, 0.2, BOX), 50);
});

test("a line path visits the points in order", () => {
  const d = linePath(
    [
      { x: 0, y: 0 },
      { x: 0.1, y: 25 },
      { x: 0.2, y: 50 },
    ],
    0.2,
    50,
    BOX,
  );
  assert.equal(d, "M10.00 45.00 L50.00 25.00 L90.00 5.00");
});

test("ticks run from zero to the top", () => {
  assert.deepEqual(ticks(50, 5), [0, 10, 20, 30, 40, 50]);
  assert.deepEqual(ticks(0.2, 4), [0, 0.05, 0.1, 0.15, 0.2]);
});

test("table cells", () => {
  assert.equal(fmtShare(0), "none");
  assert.equal(fmtShare(0.1339), "13.4%");
  assert.equal(fmtPair(33.03, 35.09), "33.03 (35.09)");
  assert.equal(fmtPair(31.9, 32.6, 1), "31.9 (32.6)");
  assert.equal(fmtDifference(0.244), "+24.4%");
  assert.equal(fmtDifference(-0.046), "-4.6%");
  assert.equal(fmtDifference(-0.0), "0.0%");
  assert.equal(fmtDifference(0.0004), "0.0%");
  assert.equal(fmtMs(8.9), "8.90");
  assert.equal(fmtMs(1.803), "1.803");
  assert.equal(fmtMs(7.03), "7.03");
  assert.equal(fmtMs(7), "7.00");
});
