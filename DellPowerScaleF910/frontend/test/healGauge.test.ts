import assert from "node:assert/strict";
import { test } from "node:test";

import { gaugeName, healGauge, healVerdict } from "../src/healGauge.ts";

const bar = { x: 2, y: 13.5, w: 42, h: 4 };
const f600 = {
  poolId: "pool-f600",
  model: "F600",
  nodes: 4,
  provisioned: true,
  rawTb: 245.76,
  usableTb: 184.32,
  usedTb: 150,
  rawAfterTb: 184.32,
  healLineTb: 122.88,
  healLinePercent: 66.7,
  healMarginTb: -27.12,
  canHeal: false,
  survivors: 3,
  survivorsBelowPoolMinimum: false,
  vhsReserveTb: 7.68,
  writesDeniedAboveTb: 178.56,
  dellFreeBandLowTb: 147.46,
  dellFreeBandHighTb: 156.67,
};

test("the gauge sits in the gap between the pool bar and its nodes", () => {
  const g = healGauge(bar, f600)!;
  const nodesTop = 18.5;
  assert.ok(g.track.y > bar.y + bar.h);
  assert.ok(g.tickY2 < nodesTop);
  assert.ok(g.tickY1 > bar.y + bar.h);
  assert.equal(g.track.x, bar.x);
  assert.equal(g.track.w, bar.w);
});

test("fill is used over usable and the tick is the heal share", () => {
  const g = healGauge(bar, f600)!;
  assert.ok(Math.abs(g.fill.w - 42 * (150 / 184.32)) < 1e-9);
  assert.ok(Math.abs(g.tickX - (2 + 42 * 0.667)) < 1e-9);
  assert.ok(g.fill.x + g.fill.w > g.tickX, "the fill passes the tick when over");
  assert.equal(g.over, true);
});

test("under the line the fill stops short of the tick", () => {
  const g = healGauge(bar, { ...f600, usedTb: 60, healMarginTb: 62.88, canHeal: true })!;
  assert.ok(g.fill.x + g.fill.w < g.tickX);
  assert.equal(g.over, false);
  assert.match(g.name, /62\.88 TB under/);
});

test("a group that is not a pool has no gauge", () => {
  assert.equal(healGauge(bar, { ...f600, provisioned: false, usableTb: 0, canHeal: null }), null);
});

test("the name says which side of the line and whose figure it is", () => {
  const name = gaugeName(f600);
  assert.match(name, /150 TB in use of 184\.32 usable/);
  assert.match(name, /Heal line at 122\.88 TB \(66\.7% of usable\)/);
  assert.match(name, /27\.12 TB over/);
  assert.match(name, /twin's estimate/);
});

test("the verdict names the pool with the least margin", () => {
  assert.equal(healVerdict([f600], "pool-f600", -27.12), "no: F600 pool 27.12 TB over");
  assert.equal(healVerdict([f600], "pool-f600", 12.88), "yes: F600 pool 12.88 TB under");
});
