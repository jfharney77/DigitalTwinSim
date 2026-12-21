// DCI-378: the upgrade-window panel's helpers, checked without a DOM. The
// fixture is the backend's answer, kept current by backend/tests/test_plan.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  againstDefault,
  bars,
  chartSummary,
  fmtCost,
  fmtPercent,
  fmtSeconds,
  fmtTimes,
  hourLabel,
  secondLeaf,
  timerReason,
} from "../src/planMarks.ts";
import type { PlanResponse } from "../src/types.ts";

const plan = JSON.parse(
  readFileSync(new URL("./fixtures/plan.json", import.meta.url), "utf8"),
) as PlanResponse;

test("formatters keep small costs visible and round large ones", () => {
  assert.equal(hourLabel(3), "03:00");
  assert.equal(fmtCost(413.404704), "413");
  assert.equal(fmtCost(23.101152), "23.1");
  assert.equal(fmtCost(0.010301), "0.01");
  assert.equal(fmtCost(4.7062), "4.7");
  assert.equal(fmtSeconds(128.578), "129 s");
  assert.equal(fmtPercent(0.0882596), "8.8%");
  assert.equal(fmtPercent(0.422), "42%");
  assert.equal(fmtPercent(3.18957e-6), "under 0.001%");
  assert.equal(fmtPercent(8.371e-5), "0.008%");
  assert.equal(fmtTimes(40132.5), "40,000 times");
  assert.equal(fmtTimes(19.201), "19 times");
});

test("one bar pair per hour on one linear scale, none taller than the chart", () => {
  const b = bars(plan, 720, 160);
  assert.equal(b.length, 24);
  assert.deepEqual(b.filter((x) => x.best).map((x) => x.hour), [plan.bestHour]);
  const tallest = Math.max(...b.map((x) => Math.max(x.atDefault, x.atBest)));
  assert.ok(Math.abs(tallest - 160) < 1e-9);
  for (const x of b) {
    assert.ok(x.atBest <= x.atDefault + 1e-9, `hour ${x.hour}`);
    assert.ok(x.x >= 0 && x.x + x.w <= 720);
  }
  // The quiet hours' tuned cost is under a pixel; at Dell's timer it is not.
  assert.ok(b[3].atBest < 0.01 && b[3].atDefault > 8);
  for (let i = 1; i < b.length; i++) assert.ok(b[i].x > b[i - 1].x + b[i - 1].w);
});

test("the reason names the ceiling at quiet hours and the balance elsewhere", () => {
  const quiet = timerReason(plan.rows[3], plan);
  assert.match(quiet, /^Held at the 600 s ceiling\. At 03:00/);
  assert.match(quiet, /would balance at 685 s\.$/);
  const peak = timerReason(plan.rows[15], plan);
  assert.match(peak, /^At 129 s the chance that leaf B's tables are still not ready is 2\.6%/);
  const none = timerReason({ ...plan.rows[3], balanceS: null }, plan);
  assert.match(none, /nothing waits\.$/);
  const floor = timerReason({ ...plan.rows[15], clamp: "floor", delayRestoreS: 5 }, plan);
  assert.match(floor, /^Held at the 5 s floor/);
  for (const r of plan.rows) {
    const held = /^Held at/.test(timerReason(r, plan));
    assert.equal(held, r.clamp !== "none", `hour ${r.hour}`);
  }
});

test("the comparison with Dell's default reads off the row", () => {
  assert.equal(againstDefault(plan.rows[15], plan), "7% below the cost at Dell's 90 s.");
  assert.equal(againstDefault(plan.rows[3], plan), "over 99% below the cost at Dell's 90 s.");
  assert.equal(againstDefault({ ...plan.rows[15], savingPercent: 0 }, plan), "The same cost as 90 s.");
});

test("the chart's description carries the cheapest and dearest hours", () => {
  const text = chartSummary(plan);
  assert.match(text, /Cheapest at 03:00 with a 600 s timer: 0\.01 against 23\.1 at Dell's 90 s\./);
  assert.match(text, /Dearest at 15:00 with a 129 s timer: 413 against 444\./);
});

test("leaf A is scheduled two ways", () => {
  assert.deepEqual(secondLeaf(plan), [
    "Same night: leaf B at 02:00, leaf A at 04:00, cost 0.038 for both.",
    "A day apart: both at 03:00, cost 0.021 for both.",
  ]);
});
