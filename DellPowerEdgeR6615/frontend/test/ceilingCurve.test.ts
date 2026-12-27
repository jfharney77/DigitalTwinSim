// The arithmetic behind the DIMM bars and the ceiling chart (node --test). The
// fixture is what GET /api/contrast serves; backend/tests/test_frontend_fixture.py
// keeps it current.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  barFrac,
  capacityRange,
  capacityText,
  capacityTicks,
  curveSummary,
  fittedIn,
  waysTo,
  xFrac,
  yFrac,
} from "../src/ceilingCurve.ts";

const contrast = JSON.parse(readFileSync(new URL("./fixtures/contrast.json", import.meta.url), "utf8"));

test("a bar grows by one equal step per doubling, and an empty slot has none", () => {
  const bars = [16, 32, 64, 128, 256].map(barFrac);
  bars.forEach((b, i) => assert.ok(Math.abs(b - (i + 1) / 5) < 1e-12));
  assert.ok(barFrac(96) > barFrac(64) && barFrac(96) < barFrac(128));
  assert.equal(barFrac(0), 0);
});

test("slots fill in order from A1, and only DIMM regions are slots", () => {
  const six = { dimms: 6, dimmGb: 64 };
  assert.equal(fittedIn("dimm-6", six)?.text, "64 GB");
  assert.equal(fittedIn("dimm-7", six)?.text, "empty");
  assert.equal(fittedIn("dimm-12", { dimms: 0, dimmGb: 0 })?.gb, 0);
  assert.equal(fittedIn("cpu", six), null);
  assert.equal(fittedIn("dimm-1"), null);
});

test("this server's line is flat and stays inside the chart", () => {
  const range = capacityRange(contrast.lines);
  assert.deepEqual(range, [192, 6144]);
  const ys = new Set(contrast.lines[0].points.map((p: { ceilingGbs: number }) => p.ceilingGbs));
  assert.deepEqual([...ys], [460.8]);
  for (const l of contrast.lines)
    for (const p of l.points) {
      assert.ok(xFrac(p.capacityGb, range) >= 0 && xFrac(p.capacityGb, range) <= 1);
      assert.ok(yFrac(p.ceilingGbs, [350, 525]) >= 0 && yFrac(p.ceilingGbs, [350, 525]) <= 1);
    }
});

test("capacity ticks double and read as Dell writes them", () => {
  assert.deepEqual(capacityTicks([192, 6144]), [192, 384, 768, 1536, 3072, 6144]);
  assert.equal(capacityText(1536), "1,536 GB");
  assert.equal(capacityText(3072), "3 TB");
});

test("three ways to 1,536 GB, fastest first", () => {
  assert.deepEqual(
    waysTo(1536, contrast.lines).map((w) => [w.line.id, w.point.ceilingGbs]),
    [["r6715-one", 499.2], ["r6615", 460.8], ["r6715-two", 384]],
  );
});

test("the chart's summary says the line is flat", () => {
  assert.match(curveSummary(contrast), /R6615, 12 modules, one per channel: 460\.8 GB\/s from 192 GB to 3 TB\./);
});
