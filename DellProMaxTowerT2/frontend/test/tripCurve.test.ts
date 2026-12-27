import assert from "node:assert/strict";
import { test } from "node:test";

import {
  CHART, describeCurve, formatMs, formatMultiple, envelopeSteps, linePoints, tripWindow, xOf, yOf,
} from "../src/tripCurve.ts";

const p = (durationMs: number, protectionMultiple: number | null, envelopeMultiple: number, cardAllowance: number) =>
  ({ durationMs, protectionMultiple, envelopeMultiple, cardAllowance });

test("the axes are logarithmic and stay inside the plot", () => {
  assert.equal(xOf(0.05), CHART.left);
  assert.equal(xOf(1000), CHART.w - CHART.right);
  const decade = xOf(1) - xOf(0.1);
  assert.ok(Math.abs(xOf(10) - xOf(1) - decade) < 1e-9);
  assert.equal(yOf(1), CHART.h - CHART.bottom);
  assert.equal(yOf(50), CHART.top);
  assert.equal(yOf(400), CHART.top);
  assert.equal(yOf(0.5), CHART.h - CHART.bottom);
  assert.ok(yOf(2) < yOf(1.5));
});

test("a spike too short to trip is drawn at the top", () => {
  const pts = linePoints([p(0.05, null, 3, 3), p(1, 2, 3, 2.5)], (c) => c.protectionMultiple);
  assert.equal(pts.split(" ")[0].split(",")[1], CHART.top.toFixed(1));
});

test("the envelope steps down exactly at the table's own times", () => {
  const cols = [
    { durationMs: 0.1, envelopeMultiple: 3.64 }, { durationMs: 1, envelopeMultiple: 3.14 },
    { durationMs: 10, envelopeMultiple: 2.64 }, { durationMs: 100, envelopeMultiple: 1.64 },
  ];
  const pts = envelopeSteps(cols, 1.14).split(" ").map((s) => s.split(",").map(Number));
  assert.equal(pts.length, 10);
  assert.equal(pts[0][0], CHART.left);
  assert.equal(pts[9][0], CHART.w - CHART.right);
  // Each drop is vertical, at 0.1, 1, 10 and 100 ms.
  for (const [i, ms] of [[1, 0.1], [3, 1], [5, 10], [7, 100]] as const) {
    assert.equal(pts[i][0], Number(xOf(ms).toFixed(1)));
    assert.equal(pts[i + 1][0], pts[i][0]);
    assert.ok(pts[i + 1][1] > pts[i][1]);
  }
});

test("multiples and times read plainly", () => {
  assert.equal(formatMultiple(1.64), "1.64×");
  assert.equal(formatMultiple(36.94), "36.9×");
  assert.equal(formatMultiple(null), "no limit");
  assert.equal(formatMs(0.1), "0.1 ms");
  assert.equal(formatMs(1000), "1 s");
});

test("the window where a full allowance trips", () => {
  const curve = [p(0.1, 7.7, 3.6, 3), p(1, 2.01, 3.1, 2.5), p(10, 1.64, 2.6, 2), p(100, 1.64, 1.64, 1.5)];
  assert.deepEqual(tripWindow(curve), { fromMs: 1, toMs: 10 });
  assert.equal(tripWindow([p(0.1, null, 4, 3), p(1, 3.3, 4, 2.5)]), null);
});

test("the chart describes itself", () => {
  const text = describeCurve("500 W", [{ durationMs: 10, protectionMultiple: 1.64, cardAllowance: 2 }]);
  assert.match(text, /10 ms: trips above 1\.64×, a card may reach 2\.00×/);
});
