import assert from "node:assert/strict";
import { test } from "node:test";
import { DRIFT_SPAN_MM, driftCurve, driftMm } from "../src/driftGlyphs.ts";

test("drift is a t squared over two, as the engine has it", () => {
  assert.equal(driftMm(500, 2000), 250);
  assert.equal(driftMm(894, 2000), 799);
  assert.equal(driftMm(895, 2000), 801);
});

test("the curve starts on the path and stays inside the strip", () => {
  const curve = driftCurve(5000, 2000);
  assert.deepEqual(curve[0], [0, 0]);
  assert.deepEqual(curve[curve.length - 1], [1000, DRIFT_SPAN_MM]);
  assert.deepEqual(driftCurve(0, 2000).at(-1), [0, 0]);
});
