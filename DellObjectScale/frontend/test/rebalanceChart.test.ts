// DCI-124: the rebalance chart's geometry and words. Run with `npm test`.
// The plan is saved from the backend with the trace and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  CHART,
  DASH,
  chartSummary,
  counterLines,
  curvePoints,
  gridLines,
  headline,
  hourMarks,
  hours,
  percentOfJob,
  place,
  polyline,
  rule,
} from "../src/rebalanceChart.ts";
import type { ObjectState, RebalancePlan } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/trace.json", import.meta.url), "utf8"),
) as { trace: ObjectState[]; rebalance: RebalancePlan };
const { trace, rebalance: plan } = FX;
const by = Object.fromEntries(plan.orders.map((o) => [o.id, o]));

test("the plan is 320 TB in 22.2 hours with three orders", () => {
  assert.equal(plan.movedTb, 320);
  assert.equal(plan.perNodeTb, 40);
  assert.equal(plan.hours, 22.2);
  assert.deepEqual(plan.orders.map((o) => o.id), ["index", "random", "chunk"]);
  assert.deepEqual(plan.orders.map((o) => o.exposureHours), [20.8, 19.8, 11.1]);
  assert.equal(plan.order, "chunk");
});

test("every curve starts at the bottom left and ends at the top right", () => {
  for (const o of plan.orders) {
    const pts = curvePoints(o);
    assert.equal(pts.length, 17);
    assert.deepEqual(pts[0], place(0, 0));
    assert.deepEqual(pts[16], place(1, 1));
    for (let i = 1; i < pts.length; i++) {
      assert.ok(pts[i].x > pts[i - 1].x, `${o.id} x advances`);
      assert.ok(pts[i].y <= pts[i - 1].y, `${o.id} never falls`);
    }
    for (const p of pts) {
      assert.ok(p.x >= CHART.left && p.x <= CHART.width - CHART.right);
      assert.ok(p.y >= CHART.top && p.y <= CHART.height - CHART.bottom);
    }
  }
});

test("the chunk order is the straight diagonal and lies above the others", () => {
  const chunk = curvePoints(by.chunk);
  const random = curvePoints(by.random);
  const index = curvePoints(by.index);
  for (let i = 1; i < 16; i++) {
    const want = place(i / 16, i / 16);
    assert.ok(Math.abs(chunk[i].y - want.y) < 1e-9);
    // Smaller y is higher on the page: more chunks protected.
    assert.ok(chunk[i].y < random[i].y, `chunk above random at ${i}`);
    assert.ok(random[i].y <= index[i].y, `random at or above index at ${i}`);
  }
});

test("index order finishes no chunk before seven eighths of the move", () => {
  const floor = place(0, 0).y;
  const pts = curvePoints(by.index);
  for (let i = 0; i <= 14; i++) assert.equal(pts[i].y, floor);
  assert.ok(pts[15].y < floor);
  assert.equal(by.index.firstProtectedHours, 19.4);
});

test("the three lines are told apart by dash, not only by colour", () => {
  const dashes = plan.orders.map((o) => DASH[o.id]);
  assert.equal(new Set(dashes).size, 3);
  assert.equal(DASH[plan.order], "");
});

test("the polyline string carries one pair per point", () => {
  const text = polyline(curvePoints(by.random));
  assert.equal(text.split(" ").length, 17);
  assert.match(text, /^6,124 /);
  assert.match(text, / 314,8$/);
});

test("grid lines and hour marks", () => {
  assert.deepEqual(gridLines().map((g) => g.share), [0, 0.5, 1]);
  assert.deepEqual(hourMarks(plan), ["0 h", "11.1 h", "22.2 h"]);
  assert.equal(hours(0), "0");
  assert.equal(hours(11.1), "11.1");
  assert.equal(hours(20), "20.0");
});

test("the words quote the plan and label the rate illustrative", () => {
  const h = headline(plan);
  assert.match(h, /^320 TB to move: 40 TB out of each of the 8 old nodes/);
  assert.match(h, /At 500 MB\/s into each new node that takes 22\.2 hours/);
  assert.match(h, /illustrative; Dell publishes no Smart Rebalance rate\.$/);
  assert.match(rule(plan), /survives 4 node losses only when all/);
  assert.match(rule(plan), /and 2 until then/);
  assert.deepEqual(plan.orders.map(percentOfJob), ["93.8%", "88.9%", "50%"]);
  const s = chartSummary(plan);
  for (const figure of ["20.8", "19.8", "11.1", "22.2"]) assert.ok(s.includes(figure));
});

test("the counter lines appear on the rebalance step and after, not before", () => {
  for (const s of trace) {
    const lines = counterLines(s, plan);
    if (s.step < 9) {
      assert.deepEqual(lines, [], `step ${s.step}`);
      continue;
    }
    assert.deepEqual(lines.map((l) => l.value), [
      "320 TB",
      "22.2 h",
      "11.1 h by chunk",
    ]);
    assert.match(lines[1].label, /illustrative rate/);
  }
  // Without the plan the lines still read, from the trace alone.
  assert.equal(counterLines(trace[9], null)[2].value, "11.1 h chunk");
});
