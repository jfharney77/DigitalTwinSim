import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { plan } from "../src/batteryPlan.ts";

const rows = JSON.parse(
  readFileSync(new URL("./battery_fixture.json", import.meta.url), "utf8"),
);
const rates = { mediaRatedH: 8, callRatedH: 5, quickChargeMediaH: 1 };

test("the panel's sum matches the Python module", () => {
  assert.ok(rows.length > 5);
  for (const { mediaH, callH, ...want } of rows) {
    assert.deepEqual(plan(mediaH, callH, rates), want, `${mediaH} h + ${callH} h`);
  }
});
