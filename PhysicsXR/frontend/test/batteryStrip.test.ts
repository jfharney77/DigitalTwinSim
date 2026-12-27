import assert from "node:assert/strict";
import { test } from "node:test";
import { strandedBand, strandedSentence, stripScale } from "../src/batteryStrip.ts";

test("the axis holds both thresholds and widens for a long cable", () => {
  const s = stripScale(44.4, 160);
  assert.equal(s.hi, 52);
  assert.ok(s.x(40) < s.x(42) && s.x(42) < s.x(44.4));
  assert.equal(s.x(0), 0);
  assert.equal(stripScale(61.2, 100).hi, 63);
});

test("a band exists only when the supply gives up above the disconnect", () => {
  assert.deepEqual(strandedBand(44.4, 42), [42, 44.4]);
  assert.equal(strandedBand(40, 42), null);
  assert.match(strandedSentence(44.42, 42, 6.08), /6\.1% of the battery, between 42 V and 44\.4 V/);
  assert.match(strandedSentence(40, 42, 0), /Nothing stranded/);
});
