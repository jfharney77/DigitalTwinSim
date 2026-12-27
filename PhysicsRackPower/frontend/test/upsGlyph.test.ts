// DCI-095: the UPS panel's two drawings, checked without a DOM. Run with
// `npm test` (node --test). The frames are saved from the engine's guided
// scenarios and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  LARGEST_PACK_WH,
  RUNTIME_CAP_MIN,
  countdown,
  fastPct,
  niceMax,
  packGeometry,
} from "../src/upsGlyph.ts";
import type { UpsFrame } from "../src/upsGlyph.ts";

interface Saved {
  nameplateWh: number;
  capacityFraction: number;
  frames: UpsFrame[];
}
const FX = JSON.parse(
  readFileSync(new URL("./fixtures/ups-and-plan.json", import.meta.url), "utf8"),
) as { runtimeCapMin: number; largestWh: number; traces: Record<string, Saved> };

const at = (s: Saved, t: number) => s.frames.findIndex((f) => f.t === t);
const near = (a: number, b: number, tol = 1e-9) =>
  assert.ok(Math.abs(a - b) <= tol, `${a} is not within ${tol} of ${b}`);

test("the constants mirror the backend's", () => {
  assert.equal(RUNTIME_CAP_MIN, FX.runtimeCapMin);
  assert.equal(LARGEST_PACK_WH, FX.largestWh);
});

test("pack geometry at 500 Wh, 0.76 and 52.7 %", () => {
  const g = packGeometry(500, 0.76, 52.7, false);
  near(g.outlineW, 25);
  near(g.trueW, 19); // 380 Wh
  near(g.fillW, 19 * 0.527);
  near(g.believedW, 25); // the panel believes the nameplate
  // The empty band is 24 % of the outline, about a quarter.
  near((g.outlineW - g.trueW) / g.outlineW, 0.24);
});

test("a self-test shrinks the belief onto the true block", () => {
  const g = packGeometry(500, 0.76, 100, true);
  near(g.believedW, g.trueW);
  near(g.fillW, g.trueW);
});

test("a 500 Wh pack is drawn a quarter the width of a 2,000 Wh one", () => {
  near(packGeometry(2000, 1, 100, false).outlineW, 100);
  near(packGeometry(1000, 1, 100, false).outlineW, 50);
  near(packGeometry(500, 1, 100, false).outlineW, 25);
});

test("pack geometry clamps what cannot be drawn", () => {
  const g = packGeometry(1000, 1.4, 130, false);
  near(g.trueW, 50);
  near(g.fillW, 50);
  near(packGeometry(1000, 0.5, -5, false).fillW, 0);
});

test("old-batteries: the lines start at 13.9 and 10.6 and both end at 10.6 min", () => {
  const s = FX.traces["old-batteries"];
  const c = countdown(s.frames, at(s, 360));
  assert.equal(c.outageStart, 60);
  assert.deepEqual(c.predicted[0], [0, 13.9]);
  assert.deepEqual(c.actual[0], [0, 10.6]);
  near(c.dark!, 10.6); // (696 - 60) / 60
  assert.deepEqual(c.predicted.at(-1), [10.6, 0]);
  assert.deepEqual(c.actual.at(-1), [10.6, 0]);
  assert.equal(c.predicted.length, c.actual.length);
});

test("old-batteries: five minutes in, the dots sit at 7.3 and 5.6", () => {
  const s = FX.traces["old-batteries"];
  const c = countdown(s.frames, at(s, 360));
  assert.ok(c.started);
  assert.deepEqual(c.dot, { x: 5, actual: 5.6, predicted: 7.3 });
  assert.equal(c.ticks, null);
  // From the start of the outage (13.9 / 10.6), not 7.3 / 5.6 = 1.30: the
  // readouts are rounded, and the true ratio is 1 / 0.76 = 1.316.
  assert.equal(c.ratio!.toFixed(2), "1.31");
  assert.equal(fastPct(c.ratio), 31);
});

test("old-batteries: at the start of the outage the ratio is 1.31", () => {
  const s = FX.traces["old-batteries"];
  const c = countdown(s.frames, at(s, 60));
  near(c.ratio!, 13.9 / 10.6);
  assert.equal(c.ratio!.toFixed(2), "1.31");
  assert.equal(fastPct(c.ratio), 31);
});

test("old-batteries: the honest line falls one minute per minute, the panel's faster", () => {
  const s = FX.traces["old-batteries"];
  const c = countdown(s.frames, at(s, 360));
  const slope = (pts: [number, number][]) => {
    const a = pts[0];
    const b = pts[pts.length - 2]; // the last point before the dark one
    return (a[1] - b[1]) / (b[0] - a[0]);
  };
  near(slope(c.actual), 1.0, 0.02);
  near(slope(c.predicted), 1.31, 0.03);
  // Thinned: about one point per 10 s over 636 s, not one per second.
  assert.ok(c.actual.length >= 60 && c.actual.length <= 70, String(c.actual.length));
});

test("old-batteries: before the outage only the two starting ticks", () => {
  const s = FX.traces["old-batteries"];
  const c = countdown(s.frames, at(s, 30));
  assert.equal(c.started, false);
  assert.equal(c.dot, null);
  // A full pack reads 14.0; the first second on battery takes it to 13.9.
  assert.deepEqual(c.ticks, { actual: 10.6, predicted: 14 });
  assert.equal(c.outageStart, 60); // known, not yet reached
  // The ratio is the outage's own (13.9 / 10.6), not 14 / 10.6 = 1.32.
  assert.equal(fastPct(c.ratio), 31);
});

test("old-batteries: after the rack is dark the dot rests at zero", () => {
  const s = FX.traces["old-batteries"];
  const c = countdown(s.frames, s.frames.length - 1);
  near(c.dot!.x, 10.6);
  assert.equal(c.dot!.actual, 0);
  assert.equal(c.dot!.predicted, 0);
  // No ratio at zero over zero: it falls back to the start of the outage.
  assert.equal(c.ratio!.toFixed(2), "1.31");
});

test("self-test-truth: the lines coincide", () => {
  const s = FX.traces["self-test-truth"];
  const c = countdown(s.frames, s.frames.length - 1);
  assert.deepEqual(c.predicted[0], [0, 10.5]);
  assert.deepEqual(c.actual[0], [0, 10.5]);
  assert.deepEqual(c.predicted, c.actual);
  assert.equal(c.ratio, 1);
  assert.equal(fastPct(c.ratio), null);
});

test("self-test-truth: before the self-test the panel still runs fast", () => {
  const s = FX.traces["self-test-truth"];
  const c = countdown(s.frames, at(s, 10));
  assert.equal(c.started, false);
  assert.deepEqual(c.ticks, { actual: 10.6, predicted: 14 });
  assert.equal(c.ratio!.toFixed(2), "1.32"); // 14.0 / 10.6, the cursor's own readouts
});

test("chemistry-choice: the lithium pack's clock runs 1.09 times fast", () => {
  const s = FX.traces["chemistry-choice"];
  assert.equal(s.capacityFraction, 0.92);
  const start = s.frames.findIndex((f) => !f.utilityOn);
  const c = countdown(s.frames, start);
  assert.deepEqual(c.predicted[0], [0, 13.9]);
  assert.deepEqual(c.actual[0], [0, 12.8]);
  assert.equal(c.ratio!.toFixed(2), "1.09");
  const g = packGeometry(s.nameplateWh, s.capacityFraction, 100, false);
  near((g.outlineW - g.trueW) / g.outlineW, 0.08); // a smaller band than VRLA's 0.24
});

test("a trace with no outage has no lines", () => {
  const s = FX.traces["no-outage"];
  const c = countdown(s.frames, 3);
  assert.equal(c.outageStart, null);
  assert.equal(c.dark, null);
  assert.deepEqual(c.actual, []);
  assert.deepEqual(c.predicted, []);
  assert.equal(c.dot, null);
  assert.ok(c.ticks && c.ticks.predicted >= c.ticks.actual);
});

test("a frame at the no-load cap is skipped, and gives no ticks", () => {
  const f = (t: number, on: boolean, p: number, a: number): UpsFrame => ({
    t, utilityOn: on, rackPowered: true, chargePct: 100, batteryWhRemaining: 500,
    predictedRuntimeMin: p, actualRuntimeMin: a, selfTested: false,
  });
  const idle = [f(0, true, 9999, 9999), f(1, true, 9999, 9999)];
  const c = countdown(idle, 0);
  assert.equal(c.ticks, null);
  assert.equal(c.ratio, null);
  const mixed = [f(0, false, 9999, 9999), f(10, false, 12, 10), f(20, false, 11.8, 9.8)];
  const m = countdown(mixed, 2);
  assert.deepEqual(m.actual.map(([, y]) => y), [10, 9.8]);
  assert.ok(m.actual.every(([, y]) => y < RUNTIME_CAP_MIN));
});

test("the lines stop where the utility comes back", () => {
  const f = (t: number, on: boolean, p: number, a: number): UpsFrame => ({
    t, utilityOn: on, rackPowered: true, chargePct: 100, batteryWhRemaining: 500,
    predictedRuntimeMin: p, actualRuntimeMin: a, selfTested: false,
  });
  const tr = [f(0, true, 13, 10), f(10, false, 13, 10), f(20, false, 12.8, 9.8), f(30, true, 12.8, 9.8)];
  const c = countdown(tr, 3);
  assert.equal(c.dark, null);
  assert.deepEqual(c.actual, [[0, 10], [10 / 60, 9.8]]);
  assert.equal(c.dot, null); // the cursor is past the outage
});

test("axis tops are round", () => {
  assert.equal(niceMax(13.9), 15);
  assert.equal(niceMax(10.5), 15);
  assert.equal(niceMax(52), 60);
  assert.equal(niceMax(700), 720);
});
