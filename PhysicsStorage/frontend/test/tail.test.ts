// DCI-070: the TypeScript port of backend/app/tail.py, checked against frames
// the backend saves (fixtures/tail.json, kept current by
// backend/tests/test_tail.py), and the knee band's use of it.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  LN100,
  gammaP,
  hasAdded,
  lgamma,
  p99OverMean,
  p99Response,
  queueFactor,
  ratioCurve,
  ratioDot,
  survival,
  tailCaption,
  tailRatio,
  tickRho,
} from "../src/tail.ts";
import type { TailModel, TailTick } from "../src/tail.ts";
import { kneeAxes, kneeCaption, kneeCurve, kneeLatency, kneeParams, kneeY } from "../src/kneeLayout.ts";
import type { KneeState } from "../src/kneeLayout.ts";

interface GridRow { scv: number; rho: number; queueFactor: number; p99: number; ratio: number; survivalAt3: number }
type Tick = TailTick & KneeState & { scenario: string; scv: number };
const FX = JSON.parse(readFileSync(new URL("./fixtures/tail.json", import.meta.url), "utf8")) as {
  fixedMultiplier: number;
  grid: GridRow[];
  ticks: Tick[];
};
const near = (a: number, b: number, tol: number, what = "") =>
  assert.ok(Math.abs(a - b) <= tol, `${what} ${a} is not within ${tol} of ${b}`);
const model = (mode: "fixed" | "pk", scv: number): TailModel => ({ mode, scv, fixedMultiplier: FX.fixedMultiplier });

test("the port gives the backend's numbers on the whole grid", () => {
  assert.equal(FX.grid.length, 54);
  for (const g of FX.grid) {
    const at = `c²=${g.scv} ρ=${g.rho}`;
    near(queueFactor(g.rho, g.scv), g.queueFactor, 1e-8, at);
    near(p99Response(1, g.rho, g.scv), g.p99, 2e-8 * Math.max(1, g.p99), at);
    near(p99OverMean(g.rho, g.scv), g.ratio, 2e-8 * Math.max(1, g.ratio), at);
    near(survival(3, 1, g.rho, g.scv), g.survivalAt3, 1e-10, at);
  }
});

test("the special functions agree with known values", () => {
  near(lgamma(1), 0, 1e-13);
  near(lgamma(5), Math.log(24), 1e-12);
  near(lgamma(0.5), 0.5 * Math.log(Math.PI), 1e-12);
  near(lgamma(1 / 0.9), -0.05449277695952626, 1e-12); // Python's math.lgamma
  near(gammaP(1, 2), 1 - Math.exp(-2), 1e-13);
  near(gammaP(2, 3), 1 - 4 * Math.exp(-3), 1e-13);
  assert.equal(gammaP(4, 0), 0);
});

test("exponential service: p99 is ln 100 times the mean at every load", () => {
  for (const rho of [0, 0.2, 0.5, 0.9, 0.98]) near(p99OverMean(rho, 1), LN100, 1e-12);
  near(LN100, 4.605, 0.001);
});

test("constant service: the ratio climbs toward the knee (3.3 at half busy, 4.3 at 90%)", () => {
  near(p99OverMean(0.5, 0), 3.275, 0.001);
  near(p99OverMean(0.9, 0), 4.273, 0.001);
  const curve = ratioCurve(0, 0.98);
  assert.equal(curve[0].rho, 0);
  near(curve[curve.length - 1].rho, 0.98, 1e-12);
  const upper = curve.filter((p) => p.rho >= 0.02);
  for (let i = 1; i < upper.length; i++) assert.ok(upper[i].ratio > upper[i - 1].ratio);
  assert.ok(curve.every((p) => p.ratio < LN100 && p.ratio > 0.99));
  // Between the two, a curve for c² = 0.5 lies between them near the knee.
  const mid = ratioCurve(0.5, 0.98);
  for (const [i, p] of mid.entries()) if (p.rho > 0.1) assert.ok(p.ratio > curve[i].ratio && p.ratio < LN100);
});

test("the fixed model is one ratio at every load", () => {
  for (const rho of [0, 0.5, 0.98]) assert.equal(tailRatio(model("fixed", 1), rho), 3);
  near(tailRatio(model("pk", 0), 0.9), 4.273, 0.001);
});

test("each saved hour's dot lies on its curve, and the knee band's p99 curve passes through the engine's p99", () => {
  let checked = 0;
  for (const s of FX.ticks) {
    if (!s.online) continue;
    const m = model("pk", s.scv);
    const dot = ratioDot(s)!;
    near(dot.rho, tickRho(s), 0);
    if (hasAdded(s)) continue;
    // The engine's utilization is unrounded and its fields are rounded: allow for it.
    near(dot.ratio, p99OverMean(dot.rho, s.scv), 0.03, `${s.scenario} h${s.tH} ratio`);
    const queue = s.scv === 1 ? undefined : (rho: number) => queueFactor(rho, s.scv);
    const p = kneeParams(s);
    near(kneeLatency(p, s.iopsDemandK, 1, queue), s.latencyMs, 0.002, `${s.scenario} h${s.tH} mean`);
    near(
      kneeLatency(p, s.iopsDemandK, (rho) => tailRatio(m, rho), queue), s.p99Ms,
      0.002 + 0.002 * s.p99Ms, `${s.scenario} h${s.tH} p99`,
    );
    checked++;
  }
  assert.ok(checked >= 8, `only ${checked} hours checked`);
});

test("with c² below 1 the mean curve is Pollaczek-Khinchine, below 1/(1 − ρ)", () => {
  const s = FX.ticks.find((t) => t.scenario === "find-the-knee" && t.scv === 0 && t.tH === 47)!;
  assert.deepEqual([s.iopsDemandK, s.iopsCapacityK, s.serviceMs], [600, 800, 0.06]);
  near(s.latencyMs, 0.06 * (1 + 0.75 / (2 * 0.25)), 0.0006);            // 0.15 ms, not 0.24
  near(s.p99Ms, 0.06 * (1 + Math.log(75) / (2 * 0.25)), 0.0006);        // the closed form
  const queue = (rho: number) => queueFactor(rho, 0);
  const pk = kneeCurve(s, 1000, 121, 1, queue);
  const mm1 = kneeCurve(s, 1000, 121);
  assert.equal(pk[0].ms, mm1[0].ms);
  for (let i = 1; i < pk.length; i++) assert.ok(pk[i].ms < mm1[i].ms);
  assert.equal(
    kneeCaption(s, 0),
    "0.06 ms × (1 + 0.75 × 1 / (2 × 0.25)) = 0.15 ms at 600k of 800k",
  );
});

test("the knee band's axis makes room for the tail curve's wall", () => {
  const trace = FX.ticks.filter((t) => t.scenario === "controller-failover");
  const plain = kneeAxes(trace)!;
  const m = model("pk", 1);
  const tall = kneeAxes(trace, (rho) => tailRatio(m, rho))!;
  assert.deepEqual(tall.ticksMs, plain.ticksMs);
  assert.equal(tall.xMaxK, plain.xMaxK);
  assert.ok(tall.yMaxMs > plain.yMaxMs);
  for (const s of trace) {
    const wall = kneeLatency(kneeParams(s), s.iopsCapacityK, LN100);
    assert.ok(wall < tall.yMaxMs);
    assert.ok(s.p99Ms < tall.yMaxMs);
    // Inside the band, not pinned to its top edge.
    assert.ok(kneeY(wall, tall, 100, 0) > 0);
  }
  // A tail of 1 is the mean: the axis is what it was.
  assert.deepEqual(kneeAxes(trace, 1), plain);
});

test("the caption writes out the hour's arithmetic", () => {
  const h30 = FX.ticks.find((t) => t.scenario === "controller-failover" && t.tH === 30)!;
  assert.equal(tailCaption(h30, model("pk", 1)), "ln 100 × 3.25 ms = 14.967 ms (4.61 × the mean)");
  const h47 = FX.ticks.find((t) => t.scenario === "find-the-knee" && t.scv === 0 && t.tH === 47)!;
  assert.equal(
    tailCaption(h47, model("pk", 0)),
    "0.06 + ln(100 × 0.75) × 0.06 / (2 × 0.25) = 0.578 ms (3.85 × the mean)",
  );
  assert.equal(tailCaption({ ...h30, p99Ms: 9.75 }, model("fixed", 1)), "3 × 3.25 ms = 9.75 ms");
  assert.equal(tailCaption({ ...h30, online: false }, model("pk", 1)), "offline: no I/O is served");
  assert.equal(tailCaption(null, model("pk", 1)), "");
  const added = { ...h30, addedMs: 0.9, latencyMs: 4.15, p99Ms: 16 };
  assert.match(tailCaption(added, model("pk", 1)), /0\.9 ms is added outside the queue/);
  assert.equal(ratioDot({ ...h30, online: false }), null);
});
