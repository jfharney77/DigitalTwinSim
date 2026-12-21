// DCI-379: the "After six" chart's geometry and wording. The fixture is the
// engine's own answer, kept current by backend/tests/test_after_six.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  EVENING_FLOOR_C,
  bandArea,
  bandEnds,
  buildingShare,
  clockAt,
  eveningLine,
  eveningTop,
  eveningY,
  headline,
  whenClock,
} from "../src/afterSix.ts";
import { PLOT } from "../src/heatPlot.ts";
import type { EveningResponse } from "../src/types.ts";

const data = JSON.parse(
  readFileSync(new URL("./fixtures/evening.json", import.meta.url), "utf8"),
) as EveningResponse;

test("the clock starts at six and wraps past midnight", () => {
  assert.equal(clockAt(0), "18:00");
  assert.equal(clockAt(2), "20:00");
  assert.equal(clockAt(6), "00:00");
  assert.equal(clockAt(6.77), "00:46");
  assert.equal(clockAt(12), "06:00");
  assert.equal(clockAt(26.64), "20:38");
});

test("the axis holds Dell's 35 degree line and any curve past it", () => {
  const curves = data.cases.map((c) => c.tempsC);
  assert.equal(eveningTop(curves), 35);
  assert.equal(eveningTop([[23, 52.9]]), 55);
  assert.equal(eveningY(EVENING_FLOOR_C, 35), PLOT.bottom);
  assert.equal(eveningY(35, 35), PLOT.top);
});

test("the two lines the reader is asked to watch are inside the plot and in order", () => {
  const top = eveningTop(data.cases.map((c) => c.tempsC));
  const cross = eveningY(data.crossingC!, top);
  const warm = eveningY(data.warmC, top);
  assert.ok(PLOT.top < warm && warm < cross && cross < PLOT.bottom);
  // Far enough apart to tell them from each other.
  assert.ok(cross - warm > 5);
});

test("a curve has one point per quarter hour and only climbs", () => {
  const top = 35;
  for (const c of data.cases) {
    const pts = eveningLine(data.hours, c.tempsC, top).split(" ").map((p) => p.split(",").map(Number));
    assert.equal(pts.length, 49);
    assert.equal(pts[0][0], PLOT.left);
    assert.equal(pts[48][0], PLOT.right);
    for (let i = 1; i < pts.length; i++) assert.ok(pts[i][1] <= pts[i - 1][1]);
  }
});

test("the band runs from the lightest room to the heaviest and encloses the central curve", () => {
  const [light, heavy] = bandEnds(data.band);
  assert.deepEqual([light.capacityKjK, heavy.capacityKjK], [300, 1200]);
  const central = data.band.find((b) => b.central)!;
  for (let i = 1; i < data.hours.length; i++) {
    assert.ok(light.idleTempsC[i] >= central.idleTempsC[i]);
    assert.ok(central.idleTempsC[i] >= heavy.idleTempsC[i]);
  }
  assert.deepEqual(central.idleTempsC, data.cases[0].tempsC);
  const pts = bandArea(data.hours, data.band, 35).split(" ");
  assert.equal(pts.length, 98);
  // Out and back: it ends where it started, at 18:00 and the start temperature.
  assert.equal(pts[0], pts[97]);
});

test("the building's share is the gap at the trace's own hour", () => {
  const share = buildingShare(data);
  assert.equal(share.hours, 2);
  assert.equal(share.serverC, 24.56);
  assert.equal(share.traceC, 28);
  assert.ok(Math.abs(share.gapK - 3.44) < 1e-9);
  assert.ok(Math.abs(share.serverK - data.serverRiseAtTraceK) < 0.006);
  assert.ok(Math.abs(share.serverK + share.gapK - (data.warmC - data.startC)) < 1e-9);
});

test("times read as hours and a clock time, or never", () => {
  assert.equal(whenClock(data.cases[0].hoursToCrossing), "6.8 h (00:46)");
  assert.equal(whenClock(data.cases[0].hoursToWarm), "14.4 h (08:26)");
  assert.equal(whenClock(data.cases[1].hoursToCrossing), "3.0 h (20:59)");
  assert.equal(whenClock(data.cases[1].hoursToWarm), "4.5 h (22:30)");
  assert.equal(whenClock(0.5), "30 min (18:30)");
  assert.equal(whenClock(26.64), "26.6 h");
  assert.equal(whenClock(null), "never");
});

test("the headline is built from the response", () => {
  assert.equal(
    headline(data),
    "Idle at 165 W, the server alone would have the room at 24.6 °C by 20:00, not 28 °C. " +
      "The other 3.4 K needs about 366 W from the building.",
  );
  const light = { ...data, buildingShareW: 0 };
  assert.match(headline(light), /the building need add nothing/);
});
