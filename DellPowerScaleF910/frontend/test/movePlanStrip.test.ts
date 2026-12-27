import assert from "node:assert/strict";
import { test } from "node:test";

import {
  CHART_W,
  PLOT_H,
  PLOT_Y,
  chartSummary,
  clock,
  finishText,
  finishX,
  hourCells,
  hourTicks,
  hourTitle,
  latencyCeiling,
  latencySegments,
  latencyY,
} from "../src/movePlanStrip.ts";

const hour = (index: number, level: string, phi: number, tb: number, p99: number | null, extra = {}) => ({
  index,
  hour: (22 + index) % 24,
  clientLoad: 0.1,
  level,
  phi,
  tbThisHour: tb,
  tbSoFar: 0,
  p99Ms: p99,
  overTarget: false,
  idleReason: "",
  ...extra,
});

// The greedy plan from 22:00: MEDIUM for 6.94 hours, then done.
const hours = [
  ...Array.from({ length: 6 }, (_, i) => hour(i, "MEDIUM", 0.3, 12.96, 3.84)),
  hour(6, "MEDIUM", 0.3, 12.24, 3.84),
  ...Array.from({ length: 17 }, (_, i) => hour(7 + i, "DONE", 0, 0, null, { idleReason: "done" })),
];
const plan = {
  id: "greedy",
  title: "Highest level that keeps the target",
  rule: "",
  hours,
  finished: true,
  totalH: 6.94,
  finishesAt: "04:56",
  finishDay: 1,
  nights: 1,
  breaksTarget: false,
  saturated: false,
  worstP99Ms: 3.84,
  pausedHours: 0,
  movedTb: 90,
};
const fullHour = (phi: number) => phi * 12 * 3.6;

test("one cell an hour, edge to edge", () => {
  const cells = hourCells(plan, fullHour);
  assert.equal(cells.length, 24);
  assert.equal(cells[0].x, 0);
  assert.ok(Math.abs(cells[23].x + cells[23].w - CHART_W) < 1e-9);
  assert.equal(cells[0].share, 1);
  assert.ok(Math.abs(cells[6].share - 12.24 / 12.96) < 1e-9, "the finishing hour is part-filled");
  assert.equal(cells[7].share, 0);
});

test("the finish marker is at total hours over hours drawn", () => {
  assert.ok(Math.abs(finishX(plan)! - (6.94 / 24) * CHART_W) < 1e-9);
  assert.equal(finishX({ hours, totalH: null }), null);
});

test("the latency line runs only while the job does and stays inside the plot", () => {
  const ceiling = latencyCeiling(plan, 5);
  assert.equal(ceiling, 6);
  const segs = latencySegments(plan, ceiling);
  assert.equal(segs.length, 7);
  for (const s of segs) {
    assert.ok(s.y >= PLOT_Y && s.y <= PLOT_Y + PLOT_H);
    assert.ok(s.y > latencyY(5, ceiling), "3.84 ms is drawn below the 5 ms target");
  }
  assert.equal(latencyY(0, ceiling), PLOT_Y + PLOT_H);
  assert.equal(latencyY(99, ceiling), PLOT_Y);
});

test("a saturated hour has no point on the line", () => {
  const bad = { hours: [hour(0, "HIGH", 0.6, 25.92, null, { overTarget: true, clientLoad: 0.45 })] };
  assert.equal(latencySegments(bad, 10).length, 0);
  assert.match(hourTitle(bad.hours[0]), /no steady state, over the target/);
});

test("the ceiling clears a plan that breaks the target", () => {
  const over = { hours: [hour(0, "HIGH", 0.6, 25.92, 7.68, { overTarget: true })] };
  assert.equal(latencyCeiling(over, 5), 10);
});

test("ticks thin out on a long plan", () => {
  assert.deepEqual(hourTicks(plan).slice(0, 3).map((t) => t.label), ["22", "00", "02"]);
  const long = { hours: Array.from({ length: 62 }, (_, i) => hour(i, "PAUSED", 0, 0, null)) };
  assert.equal(hourTicks(long).length, 11);
});

test("titles and the summary read as sentences", () => {
  assert.equal(clock(24), "00:00");
  assert.equal(hourTitle(hours[0]), "22:00, client load 10%: MEDIUM, 12.96 TB moved, p99 3.84 ms");
  assert.equal(hourTitle(hours[10]), "08:00, client load 10%: done (move finished)");
  const s = chartSummary(plan, 5);
  assert.match(s, /MEDIUM from 22:00 to 05:00; done from 05:00 to 22:00/);
  assert.match(s, /ends at 04:56, 6\.94 hours after it starts/);
  assert.match(s, /Estimates\.$/);
});

test("the finish column names the day", () => {
  assert.equal(finishText(plan), "04:56, the next day");
  assert.equal(finishText({ finished: true, finishesAt: "11:50", finishDay: 3 }), "11:50, day 4");
  assert.equal(finishText({ finished: false, finishesAt: null, finishDay: null }), "does not finish");
});
