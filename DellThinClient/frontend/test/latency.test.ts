// DCI-289: the panel's arithmetic against the backend's served answer
// (backend/tests/test_latency.py keeps the fixture current).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fixedMs, frameWaitMs, km, reachKm, rttMs, stackRows, type LatencySettings } from "../src/latency.ts";

const data = JSON.parse(readFileSync(new URL("./fixtures/latency.json", import.meta.url), "utf8"));

const settings = (fps: number): LatencySettings => ({
  partsMs: data.parts.map((p: { ms: number }) => p.ms),
  fps,
  routeFactor: data.routeFactor,
  fibreMsPerKm: data.fibreMsPerKm,
});

const near = (a: number, b: number, tol = 0.001) => assert.ok(Math.abs(a - b) <= tol, `${a} vs ${b}`);

test("every served reach row is reproduced", () => {
  assert.equal(data.reach.length, 6);
  for (const row of data.reach) {
    const b = data.budgets.find((k: { id: string }) => k.id === row.budget);
    const s = settings(row.fps);
    near(fixedMs(s), row.fixedMs);
    near(reachKm(b.ms, b.jitterMs, s), row.reachKm);
  }
});

test("the default distance reads the trace's 28 ms", () => {
  near(rttMs(data.defaultDistanceKm, settings(data.defaultFps)), data.traceRttMs);
  assert.equal(data.traceRttMs, 28);
});

test("the worked question and the cost of the frame rate", () => {
  const w = data.worked;
  near(rttMs(w.distanceKm, settings(w.slowFps)), w.rttSlowMs);
  near(rttMs(w.distanceKm, settings(w.fastFps)), w.rttFastMs);
  const s = settings(60);
  near((frameWaitMs(30) - frameWaitMs(60)) / (2 * s.fibreMsPerKm * s.routeFactor), data.frameRateCostKm);
});

test("a budget the fixed work already spends reaches nowhere", () => {
  assert.equal(reachKm(28, 0, settings(30)), 0);
});

test("labels stack so no mark's line crosses one", () => {
  assert.deepEqual(stackRows([10, 300, 600]), [2, 1, 0]);
  assert.deepEqual(stackRows([300, 10, 40]), [0, 2, 1]);
});

test("distances are shown to the nearest 10 km", () => {
  assert.equal(km(511.111), "510 km");
  assert.equal(km(4977.8), "4,980 km");
  assert.equal(km(0), "0 km");
  assert.equal(km(3), "3 km");
});
