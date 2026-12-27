// DCI-300: the restart strip's geometry and wording, checked without a DOM
// against the two guided scenarios' reports saved from the engine
// (backend/tests/test_restart.py keeps the fixture current).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { axisMax, describe, groups, perWindow, restartStrip, rowNote, verdict } from "../src/restartStrip.ts";
import type { Restart } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/restart.json", import.meta.url), "utf8"),
) as Record<string, Restart>;
const together = FX["the-restore-not-the-outage"];
const staggered = FX["staggered-restore"];

test("all together: phase A's bar crosses the trip line and phase B's does not", () => {
  const g = restartStrip(together, 300);
  const [a, b] = g.rows;
  assert.equal(a.label, "phase A");
  assert.equal(a.peakAmps, 125);
  assert.ok(a.over && a.tripped);
  assert.ok(a.barW > g.tripX);
  assert.equal(b.peakAmps, 75);
  assert.ok(!b.over && !b.tripped);
  assert.ok(b.barW < g.tripX);
  // 75 A is under the 80 A trip and over the planner's 64 A line.
  assert.ok(b.barW > g.planX);
  assert.ok(g.planX < g.tripX);
});

test("the axis leaves room past the larger of the trip and the worst group", () => {
  assert.ok(Math.abs(axisMax(together) - 125 * 1.15) < 1e-9);
  assert.ok(Math.abs(axisMax(staggered) - 80 * 1.15) < 1e-9);
  const g = restartStrip(together, 300);
  assert.ok(g.rows.every((r) => r.barW <= 300));
});

test("staggered: every bar is under the planner's line", () => {
  const g = restartStrip(staggered, 300);
  assert.ok(g.rows.every((r) => !r.over && r.barW <= g.planX));
  assert.equal(perWindow(staggered), 2);
});

test("the schedule groups outlets by delay, network and storage first", () => {
  assert.deepEqual(groups(staggered), [
    { delayS: 0, labels: ["Switch 1", "Storage 1", "DB 1", "DB 2"] },
    { delayS: 1, labels: ["Web 1", "Web 2", "App 2"] },
    { delayS: 2, labels: ["App 1"] },
  ]);
  assert.equal(groups(together).length, 1);
});

test("the wording says what happened", () => {
  assert.equal(rowNote(together.breakers[0]), "all 5 supplies together: 125 A");
  assert.equal(rowNote(staggered.breakers[0]), "2 of 5 together: 50 A");
  assert.match(verdict(together), /^phase A opened on the restore/);
  assert.match(verdict(together), /80 A instant trip/);
  assert.match(verdict(staggered), /last outlet switches on 2 s after power returns/);
  assert.match(describe(together), /phase A: all 5 supplies together: 125 A, over the trip/);
  assert.match(describe(staggered), /phase B: 2 of 3 together: 50 A/);
});

test("before any restore the verdict is a forecast", () => {
  const forecast = { ...together, restoredAtS: null };
  assert.match(verdict(forecast), /would open/);
});
