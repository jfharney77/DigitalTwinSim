// DCI-313: the director-model strip's wording, on figures the backend pins
// (backend/tests/test_lcresponse.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import { cellText, ceilingSummary, fitCellText, fmtMs, levelAt, polyline } from "../src/lcStrip.ts";

const model = {
  plain: [
    { start: 0, end: 63, ms: 118.23 },
    { start: 0, end: 255, ms: 2.09 },
    { start: 255, end: 0, ms: 9.57 },
  ],
  overdriven: [
    { start: 0, end: 63, volts: 4.065, lands: true, residualPercent: 0, ms: 1.99 },
    { start: 255, end: 0, volts: 0, lands: false, residualPercent: 26.3, ms: 9.57 },
    { start: 63, end: 0, volts: 0, lands: false, residualPercent: 6.5, ms: 6.66 },
  ],
};

test("milliseconds keep a decimal only where it matters", () => {
  assert.equal(fmtMs(118.23), "118 ms");
  assert.equal(fmtMs(9.57), "9.6 ms");
  assert.equal(fmtMs(2.09), "2.1 ms");
});

test("a cell is a time with no overdrive and a verdict with it", () => {
  assert.equal(cellText(model, "plain", 0, 63), "118 ms");
  assert.equal(cellText(model, "plain", 0, 255), "2.1 ms");
  assert.equal(cellText(model, "overdriven", 0, 63), "lands");
  assert.equal(cellText(model, "overdriven", 255, 0), "26% left");
  assert.equal(cellText(model, "overdriven", 63, 0), "6.5% left");
});

test("the diagonal and a missing transition are empty", () => {
  assert.equal(cellText(model, "plain", 63, 63), "");
  assert.equal(cellText(model, "plain", 127, 191), "");
  assert.equal(cellText(model, "overdriven", 127, 191), "");
});

test("curves are placed by the scales they are given", () => {
  const pts = polyline([[0, 0], [10, 50]], (t) => 2 * t, (v) => 100 - v);
  assert.equal(pts, "0.0,100.0 20.0,50.0");
  assert.equal(levelAt([[0, 0], [8.25, 4.4], [8.5, 5.5]], 8.33), 4.4);
});

test("the ceiling sentence counts what the backend marked", () => {
  const ceiling = [
    { start: 0, end: 63, lands: false, volts: 6, residualPercent: 84.2 },
    { start: 0, end: 255, lands: false, volts: 6, residualPercent: 99.3 },
    { start: 63, end: 127, lands: true, volts: 3.52, residualPercent: 0 },
  ];
  assert.equal(
    ceilingSummary({ ceiling, ceilingHz: 360 }),
    "In one 2.78 ms scan at 360 Hz, 1 of 3 rises land at the drive limit; none of the 2 from black does.",
  );
});

test("a check cell reads model then measured", () => {
  const cells = [{ start: 8, end: 1, measuredMs: 4.61, fittedMs: 4.44, publishedMs: 4.97, fittedErrorPercent: -3.7 }];
  assert.equal(fitCellText(cells, 8, 1), "4.44 (4.61)");
  assert.equal(fitCellText(cells, 1, 1), "");
});
