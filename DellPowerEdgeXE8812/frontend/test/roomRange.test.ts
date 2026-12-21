// DCI-403: the "to the room" counter's text, on the engine's own figures
// (backend/tests/test_room.py pins them as TRACE).
import { test } from "node:test";
import assert from "node:assert/strict";
import { fmtRange } from "../src/roomRange.ts";

test("full load reads as the range the catalog entry quotes", () => {
  assert.equal(fmtRange(461, 8611), "0.5 to 8.6 kW");
});

test("a filled, idle rack stays in watts", () => {
  assert.equal(fmtRange(157, 475), "157 to 475 W");
  assert.equal(fmtRange(0, 0), "0 W");
});

test("one unit for both ends, and one number when they round alike", () => {
  assert.equal(fmtRange(157, 2096), "0.2 to 2.1 kW");
  assert.equal(fmtRange(8158, 8611), "8.2 to 8.6 kW");
  assert.equal(fmtRange(8580, 8611), "8.6 kW");
});
