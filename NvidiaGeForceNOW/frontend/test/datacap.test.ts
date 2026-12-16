import assert from "node:assert/strict";
import { test } from "node:test";
import { month } from "../src/datacap.ts";

test("100 hours of the 4K stream against a 1.2 TB cap", () => {
  const m = month(18.9, 100, 1200, 0);
  assert.equal(Math.round(m.monthGb), 1890);
  assert.equal(m.fits, false);
  assert.equal(m.hoursToCap.toFixed(2), "63.49");
});

test("other household use comes off the cap first", () => {
  assert.equal(month(18.9, 10, 1200, 1200).hoursToCap, 0);
  assert.equal(month(5.4, 100, 1200, 660).fits, true);
});
