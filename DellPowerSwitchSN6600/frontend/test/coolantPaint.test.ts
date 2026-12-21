// DCI-381: the arithmetic behind RackView's warm side and fill front. Run with
// `npm test` (node --test). The trace is saved from the engine and kept
// current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  MANIFOLD_SHARE,
  RETURN_COLOUR,
  RISE_SCALE_K,
  SUPPLY_COLOUR,
  branchFill,
  branchRises,
  branchesFull,
  dwellProgress,
  fillFraction,
  manifoldFill,
  riseColour,
  riseLabel,
  riseTick,
} from "../src/coolantPaint.ts";

interface Step {
  step: number;
  phase: string;
  switchesFlooded: number;
  flowLpm: number;
  liquidWatts: number;
  coolantRiseC: number;
  cycleCost: number;
}

const { trace } = JSON.parse(
  readFileSync(new URL("./fixtures/rise.json", import.meta.url), "utf8"),
) as { trace: Step[] };
const at = (phase: string) => trace.find((s) => s.phase === phase)!;
const N = 8;
const red = (hex: string) => parseInt(hex.slice(1, 3), 16);
const blue = (hex: string) => parseInt(hex.slice(5, 7), 16);

test("the colour runs from the supply blue to the return red", () => {
  assert.equal(riseColour(0, RISE_SCALE_K), SUPPLY_COLOUR);
  assert.equal(riseColour(RISE_SCALE_K, RISE_SCALE_K), RETURN_COLOUR);
  // Clamped: the starved branch's 16.4 K is off the scale, not off the palette.
  assert.equal(riseColour(16.4), RETURN_COLOUR);
  assert.equal(riseColour(-1), SUPPLY_COLOUR);
  assert.equal(riseColour(5, 0), SUPPLY_COLOUR);
});

test("the return end warms with the trace's rise, step by step", () => {
  const phases = ["verify", "power", "nos", "linktrain", "steady"];
  const reds = phases.map((p) => red(riseColour(at(p).coolantRiseC)));
  const blues = phases.map((p) => blue(riseColour(at(p).coolantRiseC)));
  for (let i = 1; i < phases.length; i++) {
    assert.ok(reds[i] > reds[i - 1], `${phases[i]} is redder than ${phases[i - 1]}`);
    assert.ok(blues[i] < blues[i - 1], `${phases[i]} is less blue than ${phases[i - 1]}`);
  }
  // No watts, no rise: the return is drawn in the supply colour.
  assert.equal(riseColour(at("verify").coolantRiseC), SUPPLY_COLOUR);
  assert.equal(riseColour(at("traffic").coolantRiseC), riseColour(at("steady").coolantRiseC));
});

test("at steady every branch's return end has the same colour", () => {
  const rises = branchRises(at("steady").coolantRiseC, undefined, N);
  assert.equal(rises.length, N);
  assert.equal(new Set(rises.map((r) => riseColour(r))).size, 1);
  // A per-branch array, when the trace has one, is used as it is.
  const starved = [8.7, 8.7, 8.7, 8.7, 16.4, 8.7, 8.7, 8.7];
  assert.deepEqual(branchRises(8.7, starved, N), starved);
  assert.equal(new Set(branchRises(8.7, starved, N).map((r) => riseColour(r))).size, 2);
  // A wrong-length array is ignored.
  assert.deepEqual(branchRises(2, [1, 2], 3), [2, 2, 2]);
});

test("the tick sits at coolantRiseC on every step", () => {
  const height = 24;
  for (const s of trace) {
    const want = (Math.min(s.coolantRiseC, RISE_SCALE_K) / RISE_SCALE_K) * height;
    assert.ok(Math.abs(riseTick(s.coolantRiseC, RISE_SCALE_K, height) - want) < 1e-12, s.phase);
  }
  assert.equal(riseTick(0, RISE_SCALE_K, height), 0);
  assert.equal(riseTick(6, RISE_SCALE_K, height), 12);
  assert.equal(riseTick(99, RISE_SCALE_K, height), height);
});

test("the fill fractions add to the expected count", () => {
  const sum = (p: number) =>
    manifoldFill(p) + Array.from({ length: N }, (_, k) => branchFill(k, p, N)).reduce((a, b) => a + b, 0);
  assert.equal(sum(0), 0);
  // The manifold is full at 30 % and no branch has started.
  assert.ok(Math.abs(sum(MANIFOLD_SHARE) - 1) < 1e-9);
  assert.equal(branchesFull(MANIFOLD_SHARE, N), 0);
  // Half the remaining 70 % is four branches.
  assert.ok(Math.abs(sum(0.65) - 5) < 1e-9);
  assert.equal(branchesFull(0.65 + 1e-9, N), 4);
  assert.equal(sum(1), 9);
  assert.equal(branchesFull(1, N), N);
});

test("branch k starts only when branch k - 1 is full", () => {
  for (let i = 0; i <= 1000; i++) {
    const p = i / 1000;
    for (let k = 1; k < N; k++) {
      if (branchFill(k, p, N) > 0) assert.ok(branchFill(k - 1, p, N) >= 1 - 1e-9, `k=${k} p=${p}`);
    }
    if (branchFill(0, p, N) > 0) assert.ok(manifoldFill(p) >= 1 - 1e-9, `manifold at p=${p}`);
  }
});

test("the front never goes backwards", () => {
  for (let k = -1; k < N; k++) {
    let last = 0;
    for (let i = 0; i <= 200; i++) {
      const f = fillFraction(k, i / 200, N);
      assert.ok(f >= last && f >= 0 && f <= 1);
      last = f;
    }
    assert.equal(last, 1);
  }
});

test("the front reaches the last switch exactly when the dwell ends", () => {
  const fill = at("fill");
  const total = Math.min(fill.cycleCost, 6);
  assert.equal(total, 6);
  const seen: number[] = [];
  for (let remaining = total; remaining >= 1; remaining--) seen.push(dwellProgress(total, remaining));
  assert.deepEqual(seen.map((p) => +p.toFixed(4)), [0.1667, 0.3333, 0.5, 0.6667, 0.8333, 1]);
  // Not before the last tick of the dwell, and exactly on it.
  assert.ok(seen.slice(0, -1).every((p) => branchFill(N - 1, p, N) < 1));
  assert.equal(branchFill(N - 1, seen[seen.length - 1], N), 1);
  // Stepping by hand (no dwell running) draws the end state.
  assert.equal(dwellProgress(0, 0), 1);
  assert.equal(dwellProgress(1, 1), 1);
  assert.equal(branchesFull(dwellProgress(0, 0), N), fill.switchesFlooded);
});

test("the label reads the step's rise, watts and flow", () => {
  const label = (p: string) => riseLabel(at(p).coolantRiseC, at(p).liquidWatts, at(p).flowLpm);
  assert.equal(label("steady"), "+8.7 K at 26.4 kW, 45.6 L/min");
  assert.equal(label("linktrain"), "+7.7 K at 23.4 kW, 45.6 L/min");
  assert.equal(label("nos"), "+2.0 K at 6.1 kW, 45.6 L/min");
  assert.equal(label("power"), "+0.3 K at 960 W, 45.6 L/min");
  assert.equal(label("fill"), "+0.0 K at 0 W, 16.0 L/min");
});
