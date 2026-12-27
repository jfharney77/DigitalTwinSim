// DCI-323: the fan-tone panel's wording and chart geometry, on figures the
// backend serves (backend/tests/test_vibration.py pins them).
import { test } from "node:test";
import assert from "node:assert/strict";
import { CHART, bandSentence, choiceSentence, linePath, pct, xOf, yOf } from "../src/fanTone.ts";

test("percentages keep a decimal only where the cliff needs one", () => {
  assert.equal(pct(0.9977), "100%");
  assert.equal(pct(0.981), "98%");
  assert.equal(pct(0.0122), "1.2%");
  assert.equal(pct(0.063), "6.3%");
});

test("the chart's corners", () => {
  assert.equal(xOf(3000), CHART.left);
  assert.equal(xOf(13000), CHART.w - CHART.right);
  assert.equal(xOf(99999), CHART.w - CHART.right);
  assert.equal(yOf(1), CHART.top);
  assert.equal(yOf(0), CHART.h - CHART.bottom);
  assert.equal(yOf(-3), CHART.h - CHART.bottom);
  assert.equal(
    linePath([{ fanRpm: 3000 }, { fanRpm: 13000 }], (i) => (i ? 0 : 1)),
    `M${CHART.left.toFixed(1)},${CHART.top.toFixed(1)}L${(CHART.w - CHART.right).toFixed(1)},${(CHART.h - CHART.bottom).toFixed(1)}`,
  );
});

test("a drive with no band says so and still names its worst speed", () => {
  assert.equal(
    bandSentence(null, null, 7784, 0.981),
    "No fan speed takes writes below 90% of the bench rate. The worst is 7,784 rpm, at 98%.",
  );
  assert.equal(
    bandSentence(6368, 11480, 7784, 0.0122),
    "Writes are below 90% of the bench rate between 6,368 and 11,480 rpm. The worst is 7,784 rpm, at 1.2%.",
  );
});

test("each controller outcome reads differently", () => {
  const hold = choiceSentence("hold-low", 7700, 6368, 45.6, 60, 0.57);
  const jump = choiceSentence("jump-high", 7700, 11480, 40.5, 45, 3.31);
  const hot = choiceSentence("hold-low-hot", 7700, 5534, 47.3, 45, 0.37);
  assert.match(hold, /hold 6,368 rpm/);
  assert.match(hold, /0\.57 times/);
  assert.match(jump, /jump to 11,480 rpm/);
  assert.match(jump, /3\.31 times/);
  assert.match(hot, /over the 45 °C limit/);
  assert.equal(choiceSentence("demanded", 5000, 5000, 41.9, 60, 1), "5,000 rpm is outside the band, so the fans run it.");
  assert.equal(new Set([hold, jump, hot]).size, 3);
});
