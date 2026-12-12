// DCI-135: the write-burst chart's helpers, checked without a DOM.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  describeCase,
  findCase,
  num,
  polyline,
  rateAxisMax,
  seconds,
  ticks,
  xAt,
  yAt,
} from "../src/writeburst.ts";
import type { BurstCase } from "../src/types.ts";

const BOX = { x: 40, y: 10, w: 200, h: 100 };

function aCase(over: Partial<BurstCase>): BurstCase {
  return {
    dataId: "precompressed", nodes: 2, drr: 1, destageRate: 3, limitedBy: "drives",
    fills: true, timeToHighWaterS: 4, tauS: 1.3333, freeBurstS: 5.3333,
    hostRateAfter: 3, drainFromFullS: 5.3333, peakCacheGb: 16, drainS: 5.3333,
    offeredGb: 360, acknowledgedGb: 196, acknowledgedHardWallGb: 196,
    averageRate: 3.2667, shortfallPercent: 45.5556, verdict: "",
    series: { timesS: [0, 4, 60], cacheGb: [0, 12, 16], hostRate: [6, 6, 3] },
    ...over,
  };
}

test("a polyline maps time across the box and value up it", () => {
  assert.equal(polyline([0, 4, 8], [0, 12, 16], BOX, 8, 16), "40.0,110.0 140.0,35.0 240.0,10.0");
});

test("a polyline never leaves the box", () => {
  const pts = polyline([0, 100], [-5, 999], BOX, 50, 16).split(" ").map((p) => p.split(",").map(Number));
  for (const [x, y] of pts) {
    assert.ok(x >= BOX.x && x <= BOX.x + BOX.w);
    assert.ok(y >= BOX.y && y <= BOX.y + BOX.h);
  }
});

test("axis positions agree with the polyline", () => {
  assert.equal(yAt(12, BOX, 16), 35);
  assert.equal(xAt(4, BOX, 8), 140);
  assert.equal(yAt(0, BOX, 0), 110);
});

test("ticks are round and stay inside the axis", () => {
  assert.deepEqual(ticks(16, 4), [0, 5, 10, 15]);
  assert.deepEqual(ticks(66, 6), [0, 20, 40, 60]);
  assert.deepEqual(ticks(7, 4), [0, 2, 4, 6]);
  assert.deepEqual(ticks(0), [0]);
});

test("numbers read as the prose says them", () => {
  assert.equal(num(6), "6");
  assert.equal(num(5.3333), "5.3");
  assert.equal(num(196.0), "196");
  assert.equal(seconds(4), "4 s");
  assert.equal(seconds(null), "never");
  assert.equal(seconds(null, "unlimited"), "unlimited");
});

test("the case is picked by data type and node count", () => {
  const cases = [aCase({}), aCase({ nodes: 1, destageRate: 4 }), aCase({ dataId: "database", destageRate: 8 })];
  assert.equal(findCase(cases, "precompressed", 1)?.destageRate, 4);
  assert.equal(findCase(cases, "database", 2)?.destageRate, 8);
  assert.equal(findCase(cases, "database", 1), null);
});

test("the rate axis clears both rates", () => {
  assert.ok(rateAxisMax(6, 3) > 6);
  assert.ok(rateAxisMax(2, 8) > 8);
});

test("the description says what the curves show", () => {
  assert.match(describeCase(aCase({}), 6, 60), /peaks at 16 GB.*196 of 360 GB/);
  assert.match(describeCase(aCase({ fills: false, destageRate: 8 }), 6, 60), /stays empty/);
});
