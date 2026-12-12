// DCI-206: the numbers the power map draws. Run with `npm test` (node --test).
// The trace is saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  aloneSweep,
  aloneText,
  busStroke,
  crossesInstalledAt,
  ledgerSegments,
  splitSegments,
  watts,
} from "../src/powerGlyphs.ts";

const trace = JSON.parse(
  readFileSync(new URL("./fixtures/trace.json", import.meta.url), "utf8"),
);
const near = (a: number, b: number, tol = 0.005) =>
  assert.ok(Math.abs(a - b) <= tol, `${a} is not ${b}`);

test("outdoors the load splits 5 / 7.5 / 4.5 W and the display triples", () => {
  const sun = splitSegments(trace[3]);
  const cab = splitSegments(trace[2]);
  assert.deepEqual(sun.map((s) => watts(s.watts)), ["5 W", "7.5 W", "4.5 W"]);
  assert.deepEqual(cab.map((s) => watts(s.watts)), ["4.5 W", "2.5 W", "1.5 W"]);
  near(sun.reduce((n, s) => n + s.watts, 0), 17);
  near(cab.reduce((n, s) => n + s.watts, 0), 8.5);
  near(sun[1].width / cab[1].width, 3);
  near(sun[2].start + sun[2].width, 17 / 26);
});

test("the bus is a hairline at standby and thickest at boot", () => {
  near(busStroke(0.2), 0.31);
  near(busStroke(26), 1.6);
});

test("the open-bay window outdoors is half the one in the cab", () => {
  assert.equal(aloneText(trace[5].supplyingHours), "alone 3.1 h");
  assert.equal(aloneText(trace[9].supplyingHours), "alone 6.3 h");
  near(aloneSweep(trace[9].supplyingHours) / aloneSweep(trace[5].supplyingHours), 2);
  assert.equal(aloneSweep(268), 1);
});

test("delivery passes the 107 Wh installed 70 minutes into step 11", () => {
  const at = crossesInstalledAt(trace, 107);
  assert.ok(at);
  assert.equal(at.step, 11);
  near(at.hours, 1.16);
});

test("each pack's share of the ledger adds up to what was delivered", () => {
  const shares = ledgerSegments(trace, 11);
  assert.deepEqual(shares.map((s) => s.pack), ["A", "B", "C"]);
  near(shares.reduce((n, s) => n + s.wh, 0), trace[11].deliveredWhTotal, 0.01);
  near(ledgerSegments(trace, 10).reduce((n, s) => n + s.wh, 0), trace[10].deliveredWhTotal, 0.01);
});
