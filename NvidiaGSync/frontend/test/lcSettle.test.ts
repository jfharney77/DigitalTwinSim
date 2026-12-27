// DCI-313: the per-frame settle strip's wording and placement.
import { test } from "node:test";
import assert from "node:assert/strict";
import { barWidth, frameReading, rowsInStep, runSummary, scaleMax } from "../src/lcSettle.ts";

const frame = (index: number, over = 0, inHold = false) => ({
  index,
  holdMs: 5.556,
  expectedHoldMs: null,
  volts: 2.029,
  clipped: false,
  persistenceMs: 5.556,
  pixelSettleMs: 184.33,
  settledInHold: inHold,
  overshootOfWhite: over,
  atNextScanOfWhite: 0.01,
  blurPx: 5.33,
  blurWithSettlePx: 182.29,
});

const run = (policy: "off" | "fixed" | "variable", n: number, frames = [frame(0), frame(1), frame(2)]) => ({
  policy,
  label: policy,
  framesSettledInHold: n,
  worstSettleMs: 184.33,
  worstSettleFrame: 0,
  worstOvershootOfWhite: 0,
  worstOvershootFrame: 0,
  frames,
});

test("only the frames on screen are drawn", () => {
  assert.deepEqual(rowsInStep(run("off", 0), [1, 2]).map((f) => f.index), [1, 2]);
});

test("one scale for the run, never below one pixel", () => {
  assert.equal(scaleMax({ policies: [run("off", 0)] }), 182.29);
  assert.equal(scaleMax({ policies: [run("off", 0, [])] }), 1);
  assert.equal(barWidth(91.145, 182.29, 78), 39);
  assert.equal(barWidth(500, 182.29, 78), 78);
});

test("a frame's sentence says where it settles and any overshoot", () => {
  assert.equal(
    frameReading(frame(0)),
    "Frame 1: held 5.56 ms, settles in 184 ms, after the next scan.",
  );
  assert.equal(
    frameReading({ ...frame(4, 95.39, false), pixelSettleMs: 12.5 }),
    "Frame 5: held 5.56 ms, settles in 12.5 ms, after the next scan, overshooting by 95.4% of white.",
  );
  assert.match(frameReading(frame(2, 0, true)), /inside its hold\.$/);
});

test("the run summary names every policy", () => {
  assert.equal(
    runSummary({ policies: [run("off", 0), run("variable", 2)] }),
    "off: 0 of 3 settle inside the hold; variable: 2 of 3 settle inside the hold",
  );
});
