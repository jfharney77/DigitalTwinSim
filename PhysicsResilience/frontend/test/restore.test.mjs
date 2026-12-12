// DCI-090: the pure helpers behind the restore-order strip.
// Run: npm test (Node 22.6+ strips the TypeScript types). The plans are
// saved from the engine; backend/tests/test_frontend_fixture.py keeps the
// file equal to what the engine emits.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  againstOneBlock,
  curveSteps,
  describeCurve,
  illustrativeSystems,
  needChoices,
  policyOutcome,
  scaleSystems,
  shareAt,
  stepPath,
  verdict,
  wouldCycle,
} from "../src/restore.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/restore-plans.json", import.meta.url), "utf8"),
);
const planned = FX["as-planned"];
const steps = (plan, policy) => curveSteps(policyOutcome(plan, policy).backAtH, plan);

test("the planned curve steps where the spec's table says", () => {
  assert.deepEqual(steps(planned, "as-planned"), [
    { h: 0, pct: 0 },
    { h: 6.56, pct: 8.3 },
    { h: 12.11, pct: 75 },
    { h: 20.44, pct: 91.7 },
    { h: 48.22, pct: 98.3 },
    { h: 61.56, pct: 100 },
  ]);
});

test("one block is a single step at the last hour", () => {
  assert.deepEqual(steps(planned, "one-block"), [
    { h: 0, pct: 0 },
    { h: 61.56, pct: 100 },
  ]);
});

test("every order ends at 100% at the same hour", () => {
  for (const policy of ["one-block", "largest-first", "shared", "as-planned"]) {
    const s = steps(planned, policy);
    assert.deepEqual(s[s.length - 1], { h: planned.lastBackAtH, pct: 100 }, policy);
    for (let i = 1; i < s.length; i++) assert.ok(s[i].pct >= s[i - 1].pct, policy);
  }
});

test("the curve read at a whole hour is the share the engine counted", () => {
  const s = steps(planned, "as-planned");
  for (const [tick, pct] of Object.entries(FX.shareAtTick)) {
    assert.equal(shareAt(s, Number(tick) - planned.orderedAtH), pct, `h+${tick}`);
  }
});

test("the planned order holds more of the cost back at every hour than largest first", () => {
  const a = steps(planned, "as-planned");
  const b = steps(planned, "largest-first");
  for (let h = 0; h <= 62; h++) assert.ok(shareAt(a, h) >= shareAt(b, h), `hour ${h}`);
});

test("the path is flat, then straight up, and ends at the right edge", () => {
  const d = stepPath(steps(planned, "one-block"), planned.lastBackAtH, 260, 64);
  assert.equal(d, "M0.0,61.0 L260.0,61.0 L260.0,3.0 L260.0,3.0");
  const p = stepPath(steps(planned, "as-planned"), planned.lastBackAtH, 260, 64);
  const xs = [...p.matchAll(/[ML]([\d.]+),/g)].map((m) => Number(m[1]));
  assert.ok(xs.every((x, i) => i === 0 || x >= xs[i - 1]), "x never goes back");
  assert.equal(stepPath([], 10, 260, 64), "");
});

test("no cost entered at all still draws one step at the end", () => {
  const free = {
    ...planned,
    totalCostPerH: 0,
    systems: planned.systems.map((s) => ({ ...s, costPerH: 0 })),
  };
  const s = steps(free, "as-planned");
  assert.equal(s[s.length - 1].pct, 100);
  assert.ok(s.slice(0, -1).every((x) => x.pct === 0));
});

test("the chosen order is stated against one block", () => {
  assert.equal(againstOneBlock(planned), "976 unit-hours, 26% of one block");
  assert.equal(againstOneBlock(FX["largest-first"]), "3,240 unit-hours, 88% of one block");
  assert.equal(againstOneBlock(FX.shared), "1,848 unit-hours, 50% of one block");
});

test("the verdict says when brute force found a cheaper order, and when it did not look", () => {
  assert.match(verdict(planned), /none costs less/);
  const trap = verdict(FX.trap);
  assert.match(trap, /^A cheaper order exists/);
  assert.match(trap, /A, then B, then X/);
  assert.ok(FX.trap.bestWeightedDowntime < policyOutcome(FX.trap, "as-planned").weightedDowntime);
  assert.match(verdict(FX.unchecked), /More than eight systems/);
});

test("the curve is described for a screen reader", () => {
  const text = describeCurve(planned);
  assert.match(text, /ERP back 12\.1 hours after the restore order/);
  assert.match(text, /one block, everything back at 61\.6 hours/);
});

test("the built-in split is the engine's preset, and scales with the estate", () => {
  assert.deepEqual(illustrativeSystems(200), FX.systems);
  const half = illustrativeSystems(100);
  assert.deepEqual(half.map((s) => s.tb), [1, 10, 15, 50, 24]);
  const odd = scaleSystems(FX.systems, 200, 70);
  assert.ok(odd.reduce((n, s) => n + s.tb, 0) <= 70, "never more than the estate");
  assert.ok(odd.every((s) => s.tb > 0));
  assert.equal(scaleSystems(FX.systems, 200, 200), FX.systems);
});

test("a dependency that would close a loop is not offered", () => {
  const sys = FX.systems;
  assert.ok(wouldCycle(sys, "identity", "erp"), "ERP already waits for identity");
  assert.ok(wouldCycle(sys, "erp", "erp"));
  assert.ok(!wouldCycle(sys, "erp", "analytics"));
  assert.deepEqual(needChoices(sys, "identity").map((s) => s.id), []);
  assert.deepEqual(
    needChoices(sys, "erp").map((s) => s.id),
    ["identity", "email", "files", "analytics"],
  );
});
