// DCI-071: the filter's grain and the fan split. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  BAR_CLEAN_COLOR, BAR_DUST_COLOR, BAR_TRACK_COLOR, FILTER_CLEAN_FILL, FILTER_FOULED_FILL,
  GRAIN_COLOR, GRAIN_RADIUS, MAX_GRAIN, contrast, dustReadout, fanSplit, grainCount, grainDots,
} from "../src/filterGrain.ts";

const BOX = [3, 3, 4, 45] as const;

test("the same seed gives the same dots", () => {
  assert.deepEqual(grainDots("filter", ...BOX, 40), grainDots("filter", ...BOX, 40));
  assert.notDeepEqual(grainDots("filter", ...BOX, 40), grainDots("filter-2", ...BOX, 40));
});

test("more fouling appends dots and moves none", () => {
  const few = grainDots("filter", ...BOX, 12);
  const many = grainDots("filter", ...BOX, 48);
  assert.deepEqual(many.slice(0, 12), few);
});

test("the count is monotone in fouling, zero at zero, capped at 60", () => {
  assert.equal(grainCount(0, 50), 0);
  assert.equal(grainCount(-1, 50), 0);
  let last = 0;
  for (let f = 0; f <= 60; f += 0.5) {
    const n = grainCount(f, 50);
    assert.ok(n >= last, `count fell at ${f}%`);
    last = n;
  }
  assert.equal(grainCount(30, 50), 36);
  assert.equal(grainCount(50, 50), MAX_GRAIN);
  assert.equal(grainCount(80, 50), MAX_GRAIN);
  assert.equal(grainDots("filter", ...BOX, 500).length, MAX_GRAIN);
  assert.equal(grainDots("filter", ...BOX, 0).length, 0);
});

test("every dot sits wholly inside the filter", () => {
  const [x, y, w, h] = BOX;
  for (const d of grainDots("filter", ...BOX, MAX_GRAIN)) {
    assert.ok(d.x - GRAIN_RADIUS >= x && d.x + GRAIN_RADIUS <= x + w);
    assert.ok(d.y - GRAIN_RADIUS >= y && d.y + GRAIN_RADIUS <= y + h);
  }
});

test("the grain and the bar colours pass 3:1 against what they sit on", () => {
  assert.ok(contrast(GRAIN_COLOR, FILTER_CLEAN_FILL) >= 3);
  assert.ok(contrast(GRAIN_COLOR, FILTER_FOULED_FILL) >= 3);
  assert.ok(contrast(BAR_CLEAN_COLOR, BAR_TRACK_COLOR) >= 3);
  assert.ok(contrast(BAR_DUST_COLOR, BAR_TRACK_COLOR) >= 3);
  // The two parts of the bar are told apart by lightness as well as hue.
  assert.ok(contrast(BAR_CLEAN_COLOR, BAR_DUST_COLOR) >= 1.4);
});

const dusty = { poweredOn: true, foulingPct: 30, fanPowerW: 15.6, fanPowerCleanW: 5.2, fanCeiling: false, aliveFans: 4 };

test("the filter says what a change would save, from the engine's two fields", () => {
  const r = dustReadout(dusty);
  assert.equal(r.line1, "dust 30 %");
  assert.equal(r.line2, "change: −10 W");
  assert.ok(Math.abs(r.dustW - (dusty.fanPowerW - dusty.fanPowerCleanW)) < 1e-9);
  assert.equal(r.atCeiling, false);
});

test("at the fan cap the filter says heat, not watts", () => {
  const r = dustReadout({ ...dusty, fanPowerW: 72, fanPowerCleanW: 20, fanCeiling: true });
  assert.equal(r.line2, "fans at max: dust now costs heat");
  assert.equal(r.atCeiling, true);
});

test("a clean filter or a dark sled has no second line", () => {
  assert.equal(dustReadout({ ...dusty, foulingPct: 0, fanPowerCleanW: 15.6 }).line2, null);
  assert.equal(dustReadout({ ...dusty, foulingPct: 0, fanPowerCleanW: 15.6 }).line1, "dust 0 %");
  const dark = dustReadout({ ...dusty, poweredOn: false, fanPowerW: 0, fanPowerCleanW: 0 });
  assert.equal(dark.line2, null);
  assert.equal(dark.dustW, 0);
});

test("a fan's bar is its share of the bill, split clean against dust", () => {
  const s = fanSplit(dusty)!;
  assert.ok(Math.abs(s.perFanW - 3.9) < 1e-9);
  assert.ok(Math.abs(s.cleanFrac - 1 / 3) < 1e-9);
  assert.ok(Math.abs(s.cleanFrac + s.dustFrac - 1) < 1e-12);
  const clean = fanSplit({ ...dusty, fanPowerCleanW: 15.6 })!;
  assert.equal(clean.dustFrac, 0);
  assert.equal(fanSplit({ ...dusty, poweredOn: false }), null);
  assert.equal(fanSplit({ ...dusty, aliveFans: 0 }), null);
  assert.equal(fanSplit({ ...dusty, fanPowerW: 0, fanPowerCleanW: 0 }), null);
});
