// DCI-086: the knee band's geometry, checked without a DOM. Run with
// `npm test` (node --test, as PhysicsData and PhysicsAIFactory do). The frames
// are saved from the engine's guided scenarios and kept current by
// backend/tests/test_knee.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  KNEE_SAMPLES,
  ceilingGhostK,
  clampBinds,
  fmtIops,
  ghostCurve,
  littleLine,
  kneeAxes,
  kneeCaption,
  kneeCurve,
  kneeDot,
  kneeLatency,
  kneeParams,
  kneeTrail,
  kneeX,
  kneeY,
} from "../src/kneeLayout.ts";
import type { KneeState } from "../src/kneeLayout.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/knee.json", import.meta.url), "utf8"),
) as Record<string, KneeState[]>;

const FAILOVER = FX["controller-failover"];
const KNEE = FX["find-the-knee"];
const near = (a: number, b: number, tol = 1e-9) =>
  assert.ok(Math.abs(a - b) <= tol, `${a} is not within ${tol} of ${b}`);

/** The offered load at which a state's curve reaches utilization rho. */
const loadAtRho = (s: KneeState, rho: number) => {
  const curve = kneeCurve(s, s.iopsCapacityK * 2, 2001);
  const base = s.serviceMs * s.rebuildFactor;
  const target = base / (1 - rho) + s.addedMs;
  return curve.find((p) => p.ms >= target - 1e-9)!.dK;
};

test("(a) at no load the curve is the service time, times the rebuild penalty, plus the added milliseconds", () => {
  let checked = 0;
  for (const [id, trace] of Object.entries(FX)) {
    for (const s of trace) {
      if (!s.online) continue;
      const curve = kneeCurve(s, 1000);
      assert.equal(curve[0].dK, 0);
      near(curve[0].ms, s.serviceMs * s.rebuildFactor + s.addedMs, 1e-12);
      checked++;
    }
    assert.ok(trace.length > 0, id);
  }
  assert.ok(checked > 1000);
  // The cases that make the three terms visible.
  const rebuilding = FX["scale-out-rebuild"].find((s) => s.rebuildFactor > 1)!;
  near(kneeCurve(rebuilding, 1000)[0].ms, rebuilding.serviceMs * 1.6, 1e-12);
  const srdf = FX["sync-distance"].find((s) => s.addedMs > 0)!;
  near(kneeCurve(srdf, 1000)[0].ms, srdf.serviceMs + srdf.addedMs, 1e-12);
});

test("(b) at the ceiling the curve is on the wall: 50 times the service time", () => {
  for (const trace of Object.values(FX)) {
    for (const s of trace) {
      if (!s.online) continue;
      const p = kneeParams(s);
      near(kneeLatency(p, s.iopsCapacityK), s.serviceMs * s.rebuildFactor * 50 + s.addedMs, 1e-9);
      // Past the ceiling it stays there: the model's clamp, not a plateau in the array.
      near(kneeLatency(p, s.iopsCapacityK * 1.2), kneeLatency(p, s.iopsCapacityK), 1e-12);
    }
  }
  const h30 = FAILOVER[30];
  near(kneeLatency(kneeParams(h30), 400), 3.25, 1e-9);
  const curve = kneeCurve(h30, 1000);
  assert.equal(curve.length, KNEE_SAMPLES + 1); // 120 samples and the corner
  const corner = curve.find((p) => p.clamped)!;
  near(corner.dK, 392, 1e-9); // 0.98 × 400k
  assert.ok(curve.filter((p) => p.clamped).every((p) => Math.abs(p.ms - 3.25) < 1e-9));
  assert.ok(curve.filter((p) => !p.clamped).every((p) => p.ms < 3.25));
});

test("(c) in controller-failover the half-utilization point moves from 400k to 200k between hours 23 and 24", () => {
  assert.equal(FAILOVER[23].iopsCapacityK, 800);
  assert.equal(FAILOVER[24].iopsCapacityK, 400);
  near(loadAtRho(FAILOVER[23], 0.5), 400, 1);
  near(loadAtRho(FAILOVER[24], 0.5), 200, 0.5);
  // Same service time on both hours: the curve slid, it did not stretch.
  assert.equal(FAILOVER[23].serviceMs, FAILOVER[24].serviceMs);
  near(kneeLatency(kneeParams(FAILOVER[23]), 400), 0.13, 1e-9);
  near(kneeLatency(kneeParams(FAILOVER[24]), 200), 0.13, 1e-9);
  // Demand did not move, so the dot went straight up.
  const axes = kneeAxes(FAILOVER)!;
  assert.equal(kneeDot(FAILOVER[23], axes)!.dK, kneeDot(FAILOVER[24], axes)!.dK);
});

test("(d) every state's dot lies on its own curve", () => {
  // Within 0.5%, or within the 0.0005 ms the engine's three-place rounding of
  // latencyMs can move a small latency (0.0626 ms is reported as 0.063).
  let checked = 0;
  let worst = 0;
  for (const [id, trace] of Object.entries(FX)) {
    const axes = kneeAxes(trace)!;
    for (const s of trace) {
      if (!s.online) continue;
      const dot = kneeDot(s, axes)!;
      const onCurve = kneeLatency(kneeParams(s), s.iopsDemandK);
      const off = Math.abs(dot.ms - onCurve);
      worst = Math.max(worst, off / onCurve);
      assert.ok(
        off <= onCurve * 0.005 || off <= 0.00051,
        `${id} hour ${s.tH}: dot ${dot.ms} ms, curve ${onCurve} ms`,
      );
      checked++;
    }
  }
  assert.ok(checked > 1000);
  assert.ok(worst < 0.01, `worst relative distance ${worst}`);
});

test("hour 30 of controller-failover: curve, ghost, ceiling with its old tick, dot on the wall, caption", () => {
  const axes = kneeAxes(FAILOVER)!;
  assert.equal(axes.capMaxK, 800);
  assert.equal(axes.xMaxK, 1000);
  const h30 = FAILOVER[30];
  assert.equal(kneeCaption(h30), "0.065 ms × 1/(1 − 0.98) = 3.25 ms at 400k of 400k (clamped)");
  assert.ok(clampBinds(h30));
  // The ghost is the curve the array had: the 800k ceiling.
  const ghost = ghostCurve(FAILOVER, h30, axes.xMaxK)!;
  assert.ok(ghost);
  near(ghost.find((p) => p.clamped)!.dK, 784, 1e-9);
  assert.equal(ghostCurve(FAILOVER, FAILOVER[10], axes.xMaxK), null); // healthy: nothing to ghost
  // The old ceiling stays as a tick for 6 hours after the failure at hour 24.
  assert.equal(ceilingGhostK(FAILOVER, 23), null);
  for (let h = 24; h <= 30; h++) assert.equal(ceilingGhostK(FAILOVER, h), 800, `hour ${h}`);
  assert.equal(ceilingGhostK(FAILOVER, 31), null);
  // The dot is on the wall: at the current curve's clamped height.
  const dot = kneeDot(h30, axes)!;
  assert.deepEqual([dot.dK, dot.ms, dot.saturated], [400, 3.25, false]);
  near(dot.ms, kneeLatency(kneeParams(h30), dot.dK), 1e-9);
  // Before the failure the same demand cost 0.13 ms.
  assert.equal(kneeCaption(FAILOVER[23]), "0.065 ms × 1/(1 − 0.50) = 0.13 ms at 400k of 800k");
});

test("hour 50 of find-the-knee: the dot at 780k and 2.4 ms, with the trail from 600k and 0.24 ms", () => {
  const axes = kneeAxes(KNEE)!;
  const dot = kneeDot(KNEE[50], axes)!;
  assert.deepEqual([dot.dK, dot.ms], [780, 2.4]);
  const trail = kneeTrail(KNEE, 50, axes);
  assert.equal(trail.length, 12);
  assert.deepEqual(trail.map((d) => d.age), [12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]);
  assert.deepEqual([trail[0].dK, trail[0].ms], [600, 0.24]);
  assert.ok(trail.slice(0, 10).every((d) => d.dK === 600 && d.ms === 0.24));
  assert.ok(trail.slice(10).every((d) => d.dK === 780 && d.ms === 2.4));
  assert.equal(kneeCaption(KNEE[50]), "0.06 ms × 1/(1 − 0.975) = 2.4 ms at 780k of 800k");
  assert.equal(kneeTrail(KNEE, 0, axes).length, 0);
  assert.equal(kneeTrail(KNEE, 3, axes).length, 3);
});

test("the axes hold every curve and every dot of the run, and the ticks are 10 times apart", () => {
  for (const [id, trace] of Object.entries(FX)) {
    const axes = kneeAxes(trace)!;
    assert.ok(axes, id);
    near(axes.xMaxK, axes.capMaxK * 1.25, 1e-9);
    assert.equal(axes.ticksMs.length, 3);
    near(axes.ticksMs[1] / axes.ticksMs[0], 10, 1e-9);
    near(axes.ticksMs[2] / axes.ticksMs[1], 10, 1e-9);
    assert.ok(axes.ticksMs[2] <= axes.yMaxMs * (1 + 1e-12), id);
    for (const s of trace) {
      if (!s.online) continue;
      assert.ok(s.latencyMs <= axes.yMaxMs && s.latencyMs >= axes.yMinMs - 1e-9, `${id} hour ${s.tH}`);
      assert.ok(kneeLatency(kneeParams(s), s.iopsCapacityK) <= axes.yMaxMs, `${id} hour ${s.tH}`);
    }
    // Projection: left to right with load, bottom to top with latency (log).
    near(kneeX(0, axes, 10, 100), 10);
    near(kneeX(axes.xMaxK, axes, 10, 100), 100);
    near(kneeX(axes.xMaxK * 3, axes, 10, 100), 100);
    near(kneeY(axes.yMinMs, axes, 50, 20), 50);
    near(kneeY(axes.yMaxMs, axes, 50, 20), 20);
    const step = kneeY(axes.ticksMs[1], axes, 50, 20) - kneeY(axes.ticksMs[0], axes, 50, 20);
    near(kneeY(axes.ticksMs[2], axes, 50, 20) - kneeY(axes.ticksMs[1], axes, 50, 20), step, 1e-9);
  }
});

test("the caption names the rebuild penalty and the added milliseconds when they apply", () => {
  const rebuilding = FX["scale-out-rebuild"].find((s) => s.rebuildFactor > 1)!;
  assert.match(kneeCaption(rebuilding), /^[\d.]+ ms × 1\.6 × 1\/\(1 − 0\.\d+\) = [\d.]+ ms at [\d.]+k of [\d.]+k/);
  const srdf = FX["sync-distance"].find((s) => s.addedMs > 0)!;
  assert.match(kneeCaption(srdf), / \+ [\d.]+ ms = /);
  assert.equal(kneeCaption(null), "");
  const offline = { ...FAILOVER[0], online: false, serviceMs: 0, queueFactor: 0, rebuildFactor: 0, addedMs: 0, rhoClamp: 0 };
  assert.match(kneeCaption(offline), /^offline/);
  assert.deepEqual(kneeCurve(offline, 1000), []);
  assert.equal(ghostCurve(FAILOVER, offline, 1000), null);
  assert.equal(kneeAxes([offline]), null);
});

test("a tail factor scales the curve, so a p99 curve can share the band", () => {
  const s = KNEE[50];
  const mean = kneeCurve(s, 1000);
  const tail = kneeCurve(s, 1000, KNEE_SAMPLES, 3);
  assert.equal(mean.length, tail.length);
  mean.forEach((p, i) => near(tail[i].ms, p.ms * 3, 1e-12));
});

test("closed loop: the line N / latency passes through the dot, on a log x axis", () => {
  const trace = FX["one-thread-commit-log"];
  const axes = kneeAxes(trace)!;
  assert.ok(axes.xMinK! > 0 && axes.xMinK! < trace[0].iopsDemandK);
  for (const s of [trace[0], trace[30]]) {
    const line = littleLine(s, axes);
    assert.ok(line.length > 1);
    for (const p of line) near(p.dK * p.ms, s.littlesN!, 1e-6);
    // The dot satisfies both the line and the curve.
    near(s.iopsDemandK * s.latencyMs, s.littlesN!, 1e-3);
    near(kneeLatency(kneeParams(s), s.iopsDemandK), s.latencyMs, 1e-4);
  }
  // One request a time sits well inside the axis, not on its left edge.
  assert.ok(kneeX(trace[0].iopsDemandK, axes, 0, 100) > 5);
  assert.equal(
    kneeCaption(trace[0]),
    "0.065 ms × 1/(1 − 0.00) + 1 ms = 1.065 ms · 1 in flight ÷ 1.065 ms = 939 IOPS",
  );
  assert.equal(fmtIops(60.03), "60k IOPS");
});

test("open loop: linear x, no Little line", () => {
  const axes = kneeAxes(FAILOVER)!;
  assert.equal(axes.xMinK, undefined);
  assert.deepEqual(littleLine(FAILOVER[0], axes), []);
});
