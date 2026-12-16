import assert from "node:assert/strict";
import { test } from "node:test";
import { dustAt, dustCostPhrase } from "../src/dust.ts";

test("the dust is there until the clean event, then gone", () => {
  const events = [{ atS: 600, action: "clean-filter" }];
  assert.equal(dustAt(30, events, 599), 30);
  assert.equal(dustAt(30, events, 600), 0);
  assert.equal(dustAt(30, [], 900), 30);
});

test("the cost sentence says louder, lost watts and which minute", () => {
  assert.equal(
    dustCostPhrase(7.7, 31.9, true),
    "Last minute before cleaning, against the same run with clean vents: 7.7 dB louder, 31.9 W less reaching CPU, GPU and NPU.",
  );
  assert.match(dustCostPhrase(2.2, 0, false), /2\.2 dB louder, no watts lost\.$/);
  assert.match(dustCostPhrase(-2.7, 90.7, false), /2\.7 dB quieter, because/);
});
