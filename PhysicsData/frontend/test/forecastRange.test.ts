// DCI-085: the forecast tile's words and bar, checked without a DOM. The
// frames are saved from the engine's days-to-full scenario and kept current
// by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { AXIS_STEPS, axisFor, forecastReadout } from "../src/forecastRange.ts";
import type { SimState } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/find-the-bottleneck.json", import.meta.url), "utf8"),
) as { forecastFrames: Record<string, SimState> };

const HOURS = [0, 36, 72, 120, 216, 240, 252, 264, 408];
const at = (h: number) => forecastReadout(FX.forecastFrames[String(h)]);

test("the fixture holds every hour the tests read", () => {
  assert.deepEqual(Object.keys(FX.forecastFrames).map(Number).sort((a, b) => a - b), HOURS);
});

test("a day after the rate change the tile reports a range and keeps the headline", () => {
  const r = at(72);
  assert.equal(r.status, "rate-changed");
  assert.equal(r.hasRange, true);
  assert.equal(r.headline, "39.3 days");
  assert.equal(r.words, "the fill rate changed: 16.7 to 39.3 days");
  assert.equal(r.compact, "16.7 to 39.3 d");
  assert.equal(r.compactStatus, "fill rate changed");
  assert.equal(r.note, null);
  // The headline is the high end here: the week-long fit still reads slow.
  assert.equal(r.headFrac, r.highFrac);
  assert.equal(r.checkFrac, r.lowFrac);
  assert.ok(r.lowFrac < r.highFrac);
  assert.equal(r.detectH, 4);
});

test("a steady forecast is one number, no range", () => {
  for (const h of [36, 216, 264, 408]) {
    const r = at(h);
    assert.equal(r.status, "steady", `h=${h}`);
    assert.equal(r.hasRange, false, `h=${h}`);
    assert.equal(r.lowFrac, r.highFrac, `h=${h}`);
    assert.equal(r.headFrac, r.checkFrac, `h=${h}`);
    assert.equal(r.words, "steady: the 24 h and 168 h fits agree", `h=${h}`);
  }
  assert.equal(at(216).headline, "10.7 days");
  assert.equal(at(216).compact, "10.7 d");
});

test("after the expansion the tile says the fit restarted and never reads never", () => {
  for (const h of [240, 252]) {
    const r = at(h);
    assert.equal(r.status, "rebaselined", `h=${h}`);
    assert.equal(r.finite, true, `h=${h}`);
    assert.equal(r.note, "capacity changed: fit restarted", `h=${h}`);
    assert.equal(r.hasRange, false, `h=${h}`);
  }
  assert.equal(at(240).headline, "23.7 days");
  assert.equal(at(252).headline, "23.2 days");
  assert.equal(at(264).note, null);
});

test("with no history there is nothing to draw and the tile says so", () => {
  const r = at(0);
  assert.equal(r.finite, false);
  assert.equal(r.headline, "not filling");
  assert.equal(r.compact, "not filling");
  assert.equal(r.headFrac, 0);
  assert.equal(r.detectH, null);
});

test("every mark sits on the bar, with room to the right of the range", () => {
  for (const h of HOURS) {
    const r = at(h);
    for (const f of [r.lowFrac, r.highFrac, r.headFrac, r.checkFrac]) {
      assert.ok(f >= 0 && f <= 1, `h=${h} frac=${f}`);
    }
    if (r.finite) {
      assert.ok(r.highFrac <= 1 / 1.1 + 1e-9, `h=${h}`);
      assert.ok((AXIS_STEPS as readonly number[]).includes(r.axisMax), `h=${h}`);
    }
  }
  assert.equal(at(72).axisMax, 45);
  assert.equal(at(36).axisMax, 180);
  assert.equal(axisFor(4.0), 5);
  assert.equal(axisFor(998), 1000);
});

test("the detection score is blank until the console has flagged a change", () => {
  assert.equal(at(36).detectH, null);
  assert.equal(at(408).detectH, 4);
});
