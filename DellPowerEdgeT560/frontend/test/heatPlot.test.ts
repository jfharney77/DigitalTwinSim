import { test } from "node:test";
import assert from "node:assert/strict";
import {
  FLOOR_C,
  PLOT,
  UA_VALUES,
  ceilingC,
  linePoints,
  whenText,
  xAt,
  yAt,
  yTicks,
} from "../src/heatPlot.ts";

test("the axis always reaches past Dell's 35 degree line and the hottest curve", () => {
  assert.equal(ceilingC([{ tempsC: [23, 26] }]), 40);
  assert.equal(ceilingC([{ tempsC: [23, 80.97] }]), 85);
});

test("the plot corners", () => {
  assert.equal(xAt(0, 12), PLOT.left);
  assert.equal(xAt(12, 12), PLOT.right);
  assert.equal(yAt(FLOOR_C, 40), PLOT.bottom);
  assert.equal(yAt(40, 40), PLOT.top);
  assert.equal(linePoints([0, 12], [20, 40], 40), "13.00,84.00 196.00,6.00");
});

test("ticks start at the floor and stay inside", () => {
  assert.deepEqual(yTicks(40), [20, 25, 30, 35, 40]);
  assert.deepEqual(yTicks(85), [20, 30, 40, 50, 60, 70, 80]);
});

test("times are said in minutes, hours or never", () => {
  assert.equal(whenText(null), "never");
  assert.equal(whenText(0), "at once");
  assert.equal(whenText(0.4), "after 24 min");
  assert.equal(whenText(1.44), "after 1.4 h");
  assert.equal(UA_VALUES[0], 30);
});
