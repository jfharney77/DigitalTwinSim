// The supply-heat chart's geometry, on the backend's own figures for the
// default order (backend/tests/test_engine.py pins 32.1 W and 14.3 W).
import { test } from "node:test";
import assert from "node:assert/strict";
import { HEAT_BOX, heatPath, heatScale, heatSentence, niceMax, ticks } from "../src/heat.ts";
import type { CurvePoint } from "../src/types.ts";

const pt = (dcWatts: number, small: number | null, large: number): CurvePoint => ({
  dcWatts,
  smallEfficiencyPercent: small === null ? null : 80,
  largeEfficiencyPercent: 90,
  smallHeatWatts: small,
  largeHeatWatts: large,
  smallEstimated: dcWatts < 36,
  largeEstimated: dcWatts < 72,
});
const CURVE = [pt(10, 3.6, 2.5), pt(90, 15.9, 9.6), pt(180, 39.5, 15.7), pt(360, null, 44.5)];

test("axes round up to labelled ticks", () => {
  assert.equal(niceMax(360, 60), 360);
  assert.equal(niceMax(44.5, 10), 50);
  assert.equal(niceMax(0, 10), 10);
  assert.deepEqual(ticks(50, 10), [0, 10, 20, 30, 40, 50]);
});

test("the scale spans the plot area and clamps", () => {
  const s = heatScale(CURVE);
  assert.equal(s.maxDc, 360);
  assert.equal(s.maxHeat, 50);
  assert.equal(s.x(0), HEAT_BOX.left);
  assert.equal(s.x(360), HEAT_BOX.w - HEAT_BOX.right);
  assert.equal(s.x(999), HEAT_BOX.w - HEAT_BOX.right);
  assert.equal(s.y(0), HEAT_BOX.h - HEAT_BOX.bottom);
  assert.equal(s.y(50), HEAT_BOX.top);
});

test("the small supply's line stops at its rating and lies above the large one's", () => {
  const s = heatScale(CURVE);
  const small = heatPath(CURVE, "small", s);
  const large = heatPath(CURVE, "large", s);
  assert.equal(small.split("L").length, 3);
  assert.equal(large.split("L").length, 4);
  assert.ok(small.startsWith("M") && large.startsWith("M"));
  // More heat is higher on the page, which is a smaller y.
  assert.ok(s.y(39.5) < s.y(15.7));
});

test("the sentence names both supplies, or says one cannot carry the load", () => {
  assert.equal(
    heatSentence(155, { name: "180 W Bronze", heat: 32.1 }, { name: "360 W Platinum", heat: 14.3 }),
    "At 155 W of DC load the 180 W Bronze supply keeps 32.1 W as heat and the 360 W Platinum supply would keep 14.3 W, 17.8 W less.",
  );
  assert.match(
    heatSentence(245, { name: "360 W Platinum", heat: 24.5 }, { name: "180 W Bronze", heat: null }),
    /cannot carry this load/,
  );
  assert.equal(heatSentence(0, { name: "a", heat: 0 }, { name: "b", heat: 0 }), "Nothing is drawing power at this step.");
});
