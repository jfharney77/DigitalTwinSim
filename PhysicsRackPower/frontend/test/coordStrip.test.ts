// DCI-389: the band strip's geometry and wording, checked without a DOM
// against cases saved from the engine (backend/tests/test_coordination.py
// keeps the fixture current).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  AXIS_MAX_A,
  AXIS_MIN_A,
  ampsToX,
  describe,
  strip,
  tripLevel,
  verdict,
} from "../src/coordStrip.ts";
import type { Coordination } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/coordination.json", import.meta.url), "utf8"),
) as { cases: Record<string, Coordination> };
const { c32, d63, d32, none, weak } = FX.cases;
const near = (a: number, b: number, tol = 1e-9) =>
  assert.ok(Math.abs(a - b) <= tol, `${a} is not within ${tol} of ${b}`);

test("the axis is logarithmic and clamps at its ends", () => {
  near(ampsToX(AXIS_MIN_A, 300), 0);
  near(ampsToX(AXIS_MAX_A, 300), 300);
  near(ampsToX(300, 300), 150); // the geometric middle of 30 and 3,000
  near(ampsToX(1, 300), 0);
  near(ampsToX(1e6, 300), 300);
});

test("every band of one curve type is the same width", () => {
  const g = strip(c32, 300);
  const [phase, feed] = g.rows;
  assert.equal(phase.name, "C16");
  assert.equal(feed.name, "C32");
  near(phase.sureX - phase.mayX, feed.sureX - feed.mayX);
  // C32's band starts where C16's ends: 160 A.
  near(feed.mayX, phase.sureX);
  assert.equal(g.limitX, feed.mayX);
});

test("the needle is right of the C32 band and left of the D63 band", () => {
  const a = strip(c32, 300);
  assert.ok(a.needleX > a.rows[1].sureX);
  const b = strip(d63, 300);
  assert.ok(b.needleX < b.rows[1].mayX);
  assert.ok(b.needleX > b.rows[0].sureX);
  near(a.needleX, b.needleX); // same source and cord
});

test("trip levels mirror the engine's", () => {
  for (const c of [c32, d63, d32, weak]) {
    assert.equal(tripLevel(c.branch, c.faultAmps!), c.branchTrip);
    assert.equal(tripLevel(c.feed!, c.faultAmps!), c.feedTrip);
  }
});

test("the sentence says what the engine did", () => {
  assert.match(verdict(c32), /588 A/);
  assert.match(verdict(c32), /sure to trip/);
  assert.match(verdict(c32), /whole PDU goes dark/);
  assert.equal(c32.feedOpened, true);
  assert.match(verdict(d63), /under the 630 A/);
  assert.match(verdict(d63), /one phase goes dark/);
  assert.equal(d63.feedOpened, false);
  assert.match(verdict(d32), /may trip/);
  assert.match(verdict(d32), /worse case/);
  assert.equal(d32.worstCasePlayed, true);
  assert.match(verdict(none), /no feed breaker is modelled/);
  assert.match(verdict(weak), /73 A/);
  assert.match(verdict(weak), /under the 80 A/);
  assert.match(verdict(weak), /thermal release/);
});

test("without a feed breaker there is one row and no limit", () => {
  const g = strip(none, 300);
  assert.equal(g.rows.length, 1);
  assert.equal(g.limitX, null);
});

test("the description names both bands in amps", () => {
  const d = describe(c32);
  assert.match(d, /C16 may trip from 80 A and is sure to at 160 A/);
  assert.match(d, /C32 may trip from 160 A and is sure to at 320 A/);
});
