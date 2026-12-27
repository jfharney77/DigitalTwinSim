// The arithmetic behind the licence curve. Run with `npm test` (node --test).
// The fixture is saved from the engine and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  LICENCE_MAX,
  SLIDER_STEPS,
  bestAt,
  costAt,
  costRange,
  curveSummary,
  envelopeSegments,
  licenceAtFrac,
  licenceText,
  licenceToSlider,
  roundLicence,
  samples,
  sliderToLicence,
  usd,
  xFrac,
  yFrac,
} from "../src/licenceCurve.ts";
import type { Cross, Line } from "../src/licenceCurve.ts";

interface Scenario {
  workUnit: string;
  lines: Line[];
  crossovers: Cross[];
  steps: { licence: number; best: string; bestCostPerWork: number }[];
}

const FIXTURE: Record<string, Scenario> = JSON.parse(
  readFileSync(new URL("./fixtures/licence.json", import.meta.url), "utf8"),
);
const STORY = FIXTURE["amd-clocks"];

test("the cheapest line at each step is the engine's winner, at the engine's cost", () => {
  for (const [id, sc] of Object.entries(FIXTURE)) {
    assert.equal(sc.lines.length, 18, id);
    for (const s of sc.steps) {
      const best = bestAt(sc.lines, s.licence);
      assert.equal(best?.id, s.best, `${id} at ${s.licence}`);
      // The served lines are rounded to six places; the cost to two.
      assert.ok(Math.abs(costAt(best!, s.licence) - s.bestCostPerWork) < 0.02, `${id} at ${s.licence}`);
    }
  }
});

test("the winner changes exactly at the engine's crossovers", () => {
  for (const [id, sc] of Object.entries(FIXTURE)) {
    for (const c of sc.crossovers) {
      const eps = Math.max(0.05, c.licencePerCoreYear * 1e-4);
      assert.equal(bestAt(sc.lines, c.licencePerCoreYear - eps)?.id, c.fromId, `${id} below ${c.licencePerCoreYear}`);
      assert.equal(bestAt(sc.lines, c.licencePerCoreYear + eps)?.id, c.toId, `${id} above ${c.licencePerCoreYear}`);
    }
  }
});

test("the envelope's segments are the crossovers, end to end", () => {
  const segs = envelopeSegments(STORY.lines, STORY.crossovers);
  assert.deepEqual(segs.map((s) => s.id), ["9845", "9655p", "9575f", "9175f"]);
  assert.deepEqual(segs.map((s) => s.from), [0, 14.92, 268.35, 12617.1]);
  assert.equal(segs[segs.length - 1].to, LICENCE_MAX);
  for (let i = 1; i < segs.length; i++) assert.equal(segs[i].from, segs[i - 1].to);
  // The parts flagged onEnvelope by the engine are the segments' parts.
  assert.deepEqual(
    STORY.lines.filter((l) => l.onEnvelope).map((l) => l.id).sort(),
    segs.map((s) => s.id).sort(),
  );
  const est = envelopeSegments(FIXTURE["cube-root"].lines, FIXTURE["cube-root"].crossovers);
  assert.deepEqual(est.map((s) => s.id), ["9845", "9745", "9655p", "9575f", "9475f", "9175f"]);
});

test("an envelope with no crossovers is one segment, and no lines is none", () => {
  const one: Line = { id: "a", model: "A", cores: 1, intercept: 1, slope: 1, onEnvelope: true };
  assert.deepEqual(envelopeSegments([one], []), [{ id: "a", model: "A", from: 0, to: LICENCE_MAX }]);
  assert.deepEqual(envelopeSegments([], []), []);
  assert.equal(bestAt([], 5), null);
});

test("a crossover past the end of the axis is not drawn", () => {
  const segs = envelopeSegments(STORY.lines, STORY.crossovers, 1000);
  assert.deepEqual(segs.map((s) => s.id), ["9845", "9655p", "9575f"]);
  assert.equal(segs[2].to, 1000);
});

test("on a tie the flatter line wins", () => {
  const steep: Line = { id: "s", model: "S", cores: 1, intercept: 0, slope: 2, onEnvelope: true };
  const flat: Line = { id: "f", model: "F", cores: 1, intercept: 10, slope: 1, onEnvelope: true };
  assert.equal(bestAt([steep, flat], 10)?.id, "f");
  assert.equal(bestAt([flat, steep], 10)?.id, "f");
  assert.equal(bestAt([steep, flat], 9)?.id, "s");
});

test("the licence scale has a place for zero and runs to the maximum", () => {
  assert.equal(xFrac(0), 0);
  assert.equal(xFrac(LICENCE_MAX), 1);
  assert.equal(xFrac(-5), 0);
  assert.equal(xFrac(1e9), 1);
  let last = -1;
  for (const l of [0, 1, 10, 100, 1000, 10000, 20000]) {
    assert.ok(xFrac(l) > last);
    last = xFrac(l);
    assert.ok(Math.abs(licenceAtFrac(xFrac(l)) - l) < 1e-6 * Math.max(1, l));
  }
});

test("the slider lands on round prices and comes back to where it was", () => {
  assert.equal(sliderToLicence(0), 0);
  assert.equal(sliderToLicence(SLIDER_STEPS), LICENCE_MAX);
  for (const l of [0, 10, 20, 100, 300, 1000, 2000, 5000, 15000]) {
    assert.equal(sliderToLicence(licenceToSlider(l)), l, String(l));
  }
  assert.equal(roundLicence(0), 0);
  assert.equal(roundLicence(3.4), 3);
  assert.equal(roundLicence(268.35), 270);
  assert.equal(roundLicence(12617.1), 13000);
  let last = -1;
  for (let p = 0; p <= SLIDER_STEPS; p += 25) {
    const l = sliderToLicence(p);
    assert.ok(l >= last);
    last = l;
  }
});

test("the cost scale holds every line across the axis", () => {
  const range = costRange(STORY.lines);
  for (const l of STORY.lines) {
    for (const [, c] of samples(l)) {
      assert.ok(c >= range[0] && c <= range[1]);
      const f = yFrac(c, range);
      assert.ok(f >= 0 && f <= 1);
    }
  }
  assert.equal(yFrac(range[0], range), 0);
  assert.equal(yFrac(range[1], range), 1);
  assert.deepEqual(costRange([]), [1, 10]);
});

test("samples run from one end of a segment to the other on the line", () => {
  const l = STORY.lines[0];
  const pts = samples(l, 14.92, 268.35, 10);
  assert.equal(pts.length, 11);
  assert.ok(Math.abs(pts[0][0] - 14.92) < 1e-9 && Math.abs(pts[10][0] - 268.35) < 1e-6);
  for (const [x, y] of pts) assert.ok(Math.abs(y - costAt(l, x)) < 1e-12);
});

test("money and licences are worded the way the page prints them", () => {
  assert.equal(usd(8.75), "$8.75");
  assert.equal(usd(459.97), "$459.97");
  assert.equal(usd(132471.02), "$132,471");
  assert.equal(usd(0), "$0.00");
  assert.equal(licenceText(0), "no licence");
  assert.equal(licenceText(2000), "$2,000 a core a year");
  assert.equal(licenceText(20), "$20 a core a year");
});

test("the chart's description names the winner and every crossover", () => {
  const text = curveSummary(STORY.lines, STORY.crossovers, 2000, STORY.workUnit);
  assert.match(text, /18 processors/);
  assert.match(text, /At \$2,000 a core a year the cheapest is the 64-core EPYC 9575F at \$459\.97 per core-GHz/);
  assert.match(text, /\$14\.92 \(EPYC 9845 to EPYC 9655P\)/);
  assert.match(text, /\$12,617 \(EPYC 9575F to EPYC 9175F\)/);
  assert.match(curveSummary(STORY.lines, STORY.crossovers, 0, STORY.workUnit), /At no licence the cheapest is the 160-core EPYC 9845/);
  assert.equal(curveSummary([], [], 0, "x"), "No cost lines loaded.");
});
