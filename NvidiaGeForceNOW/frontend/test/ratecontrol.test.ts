// DCI-308: the page's copy of the rate controller's frame loop, held to the
// backend's answers saved by backend/tests/test_frontend_fixture.py, and the
// geometry of the ladder drawn from it. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  boundPpm,
  capacityAt,
  capacityPath,
  dwellFrames,
  lagFrames,
  lateRuns,
  meanRateBetween,
  parseRateHash,
  ratePath,
  runLadder,
  safeMargin,
  xOf,
  yOf,
} from "../src/ratecontrol.ts";
import type { LadderConstants, LadderPolicy } from "../src/ratecontrol.ts";

const fx = JSON.parse(
  readFileSync(new URL("./fixtures/ratecontrol.json", import.meta.url), "utf8"),
);
const K: LadderConstants = {
  fps: fx.fps,
  slackUs: fx.slackUs,
  quietUs: fx.controller.quietUs,
  rateMaxBps: fx.controller.rateMaxBps,
  rateFloorBps: fx.controller.rateFloorBps,
  rateQuantumBps: fx.controller.rateQuantumBps,
};
const POLICY: Record<string, LadderPolicy> = Object.fromEntries(
  fx.policies.map((p: LadderPolicy & { id: string }) => [p.id, p]),
);
const BOX = { x0: 40, x1: 640, y0: 10, y1: 160, maxBps: 50_000_000 };

test("frames, dwell and bound match the backend's", () => {
  assert.deepEqual([10_000, 20_000, 30_000, 40_000].map((l) => lagFrames(l, 120)), [1, 2, 4, 5]);
  assert.equal(lagFrames(fx.controller.feedbackLagUs, K.fps), fx.controller.lagFrames);
  assert.equal(dwellFrames(POLICY.bound, 2, 120), fx.controller.dwellFrames);
  assert.equal(dwellFrames(POLICY.bound, 5, 120), 13);
  assert.equal(dwellFrames(POLICY["jump-50ms"], 5, 120), 7);
  assert.equal(boundPpm(8000, 2, K.slackUs, K.fps), fx.controller.boundPpm);
  assert.equal(boundPpm(16000, 2, K.slackUs, K.fps), 0);
});

test("the default ladder is the backend's, change for change", () => {
  const r = runLadder(fx.ladder.capacity, fx.ladder.frames, fx.ladder.startRateBps, K, POLICY.bound, {
    thresholdUs: fx.controller.thresholdUs,
    backoffPct: fx.controller.backoffPct,
    lagUs: fx.controller.feedbackLagUs,
  });
  assert.deepEqual(r.changes, fx.ladder.changes);
  assert.deepEqual(r.lateFrames, fx.ladder.lateFrames);
  assert.equal(r.late, 10);
  assert.equal(r.meanRateBps, fx.ladder.meanRateBps);
  assert.equal(r.peakUs, fx.ladder.peakUs);
});

test("every policy at 36 settings gives the backend's counts", () => {
  assert.equal(fx.cases.length, 216);
  for (const c of fx.cases) {
    const r = runLadder(fx.ladder.capacity, fx.ladder.frames, fx.ladder.startRateBps, K, POLICY[c.policy], c);
    const last = r.changes[r.changes.length - 1];
    assert.deepEqual(
      {
        late: r.late,
        lateSum: r.lateFrames.reduce((a, b) => a + b, 0),
        meanRateBps: r.meanRateBps,
        peakUs: r.peakUs,
        backoffs: r.backoffs,
        steps: r.steps,
        lastChange: last.event === "start" ? null : [last.frame, last.event, last.rateBps],
      },
      {
        late: c.late,
        lateSum: c.lateSum,
        meanRateBps: c.meanRateBps,
        peakUs: c.peakUs,
        backoffs: c.backoffs,
        steps: c.steps,
        lastChange: c.lastChange,
      },
      `${c.policy} lag ${c.lagUs} threshold ${c.thresholdUs} back-off ${c.backoffPct}`,
    );
  }
});

test("holding costs the drop and nothing after; jumping back costs it again and again", () => {
  const s = { thresholdUs: 8000, backoffPct: 75, lagUs: 20_000 };
  const run = (id: string) =>
    runLadder(fx.ladder.capacity, fx.ladder.frames, fx.ladder.startRateBps, K, POLICY[id], s);
  assert.equal(run("hold").late, 10);
  assert.equal(run("bound").late, 10);
  assert.ok(run("jump-250ms").late > 100);
  assert.ok(run("bound").meanRateBps > run("hold").meanRateBps);
});

test("the staircase starts at the left edge and ends at the right", () => {
  const d = ratePath(fx.ladder.changes, fx.ladder.frames, BOX);
  assert.ok(d.startsWith(`M40.0 ${yOf(42_000_000, BOX).toFixed(1)}`));
  assert.ok(d.endsWith("H640.0"));
  assert.equal((d.match(/V/g) ?? []).length, fx.ladder.changes.length - 1);
});

test("a capacity above the scale is drawn at the top of the plot", () => {
  assert.equal(yOf(100_000_000, BOX), BOX.y0);
  assert.equal(yOf(0, BOX), BOX.y1);
  assert.equal(yOf(25_000_000, BOX), 85);
  assert.equal(xOf(480, 960, BOX), 340);
  assert.equal(capacityAt(fx.ladder.capacity, 59), 100_000_000);
  assert.equal(capacityAt(fx.ladder.capacity, 60), 24_000_000);
  const d = capacityPath(fx.ladder.capacity, fx.ladder.frames, BOX);
  assert.ok(d.startsWith("M40.0 160.0") && d.endsWith("Z"));
});

test("late frames are grouped into runs", () => {
  assert.deepEqual(lateRuns(fx.ladder.lateFrames), [{ first: 63, count: 10 }]);
  assert.deepEqual(lateRuns([1, 2, 5, 9, 10]), [
    { first: 1, count: 2 },
    { first: 5, count: 1 },
    { first: 9, count: 2 },
  ]);
});

test("the hash sets the policy and the three settings", () => {
  assert.deepEqual(parseRateHash("#rate=jump-250ms,8,75,20"), {
    policy: "jump-250ms",
    thresholdUs: 8000,
    backoffPct: 75,
    lagUs: 20_000,
  });
  assert.deepEqual(parseRateHash("#phase=degrade&rate=hold"), {
    policy: "hold",
    thresholdUs: undefined,
    backoffPct: undefined,
    lagUs: undefined,
  });
  assert.deepEqual(parseRateHash("#step=8"), {});
});

test("the mean over a window is read from the changes", () => {
  const changes = fx.ladder.changes;
  const whole = meanRateBetween(changes, 0, fx.ladder.frames);
  assert.equal(Math.floor(whole), fx.ladder.meanRateBps);
  assert.equal(meanRateBetween(changes, 0, 60), 42_000_000);
  const bad = meanRateBetween(changes, 60, 660);
  assert.ok(bad > 21_000_000 && bad < 24_000_000, String(bad));
});

test("the proved margin is the backend's, and 70% is over it at a 12 ms threshold and a 40 ms lag", () => {
  for (const m of fx.margins) {
    const got = safeMargin(8000, m.lagFrames, m.dwellFrames, K.quietUs, K.slackUs, K.fps);
    assert.ok(Math.abs(got - m.safeMargin) < 1e-12, `${m.feedbackLagUs}`);
    assert.ok(fx.controller.marginPct / 100 < got);
  }
  assert.equal(safeMargin(12_000, 5, 13, K.quietUs, K.slackUs, K.fps).toFixed(3), "0.483");
  assert.equal(safeMargin(16_000, 2, 12, K.quietUs, K.slackUs, K.fps), 0);
});
