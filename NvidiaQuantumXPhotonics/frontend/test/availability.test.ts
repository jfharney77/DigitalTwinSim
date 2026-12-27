// DCI-130: the page's copy of the resiliency model against answers saved
// from backend/app/availability.py (kept current by
// backend/tests/test_frontend_fixture.py). Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  RATIO_MAX,
  RATIO_MIN,
  curve,
  engineFitFor,
  evaluate,
  fitX,
  ratioAt,
  ratioY,
  verdictLine,
} from "../src/availability.ts";
import type { ChartBox, Counts, Rates, Result, Units } from "../src/availability.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/availability.json", import.meta.url), "utf8"),
) as { counts: Counts; units: Units; cases: { rates: Rates; result: Result }[] };

const close = (a: number, b: number, what: string) =>
  assert.ok(Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(b)), `${what}: ${a} != ${b}`);

test("every saved case equals the backend's answer", () => {
  assert.ok(FX.cases.length >= 8);
  for (const [i, c] of FX.cases.entries()) {
    const got = evaluate(FX.counts, c.rates, FX.units);
    for (const key of Object.keys(c.result) as (keyof Result)[]) {
      const want = c.result[key];
      const have = got[key];
      if (want === null || have === null) {
        assert.equal(have, want, `case ${i} ${key}`);
      } else {
        close(have, want, `case ${i} ${key}`);
      }
    }
  }
});

test("the default estimates give the figures the twin quotes", () => {
  const d = evaluate(FX.counts, FX.cases[0].rates, FX.units);
  assert.equal(d.pluggable.toFixed(2), "3.12");
  assert.equal(d.cpoFaceplate.toFixed(2), "0.79");
  assert.equal(d.ratio.toFixed(2), "3.96");
  assert.equal(d.engineFitForParity!.toFixed(1), "5.1");
  assert.equal(d.engineFitForTenX, null);
});

test("engines that never fail and 1,000 FIT of module electronics reach 10.1", () => {
  const r = { ...FX.cases[0].rates, engine_fit: 0, module_fit: 1000 };
  assert.equal(evaluate(FX.counts, r, FX.units).ratio.toFixed(1), "10.1");
});

test("the ratio falls as the engine rate rises and crosses 1 at the parity rate", () => {
  const r = FX.cases[0].rates;
  let last = Infinity;
  for (let fit = 0; fit <= 40; fit += 0.5) {
    const now = ratioAt(FX.counts, r, FX.units, fit);
    assert.ok(now < last);
    last = now;
  }
  const parity = engineFitFor(FX.counts, r, FX.units, 1)!;
  close(ratioAt(FX.counts, r, FX.units, parity), 1, "ratio at parity");
});

test("the chart keeps every point inside its box, on a log scale", () => {
  const box: ChartBox = { x: 58, y: 18, w: 520, h: 196 };
  assert.equal(ratioY(box, RATIO_MAX), box.y);
  assert.equal(ratioY(box, RATIO_MIN), box.y + box.h);
  assert.equal(ratioY(box, 1e9), box.y);
  assert.equal(ratioY(box, 0), box.y + box.h);
  // Equal ratios are equal distances: 0.1 to 1 is as far as 1 to 10.
  close(ratioY(box, 0.1) - ratioY(box, 1), ratioY(box, 1) - ratioY(box, 10), "log steps");
  assert.equal(fitX(box, 0, 40), box.x);
  assert.equal(fitX(box, 40, 40), box.x + box.w);
  assert.equal(fitX(box, 99, 40), box.x + box.w);
  for (const c of FX.cases) {
    const d = curve(box, FX.counts, c.rates, FX.units, 40);
    const pts = d.split(" ").map((p) => p.slice(1).split(",").map(Number));
    assert.equal(pts.length, 81);
    for (const [x, y] of pts) {
      assert.ok(x >= box.x && x <= box.x + box.w, `x ${x}`);
      assert.ok(y >= box.y && y <= box.y + box.h, `y ${y}`);
    }
    // The curve never rises to the right.
    for (let i = 1; i < pts.length; i++) assert.ok(pts[i][1] >= pts[i - 1][1]);
  }
});

test("the readout sentence says which side of ten and of level the rates land", () => {
  const d = FX.cases[0].rates;
  const line = (r: Rates) => verdictLine(evaluate(FX.counts, r, FX.units));
  assert.equal(
    line(d),
    "Co-packaged loses 4.0 times less, short of ten; no engine rate reaches ten times.",
  );
  assert.match(line({ ...d, module_fit: 1000 }), /^Ten times holds at these rates; ten times needs engines at or under 0\.01 FIT\.$/);
  assert.match(line({ ...d, engine_fit: 10 }), /^Co-packaged loses 1\.7 times more than pluggable;/);
});
