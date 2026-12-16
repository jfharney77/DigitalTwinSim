// DCI-241: the six rows of the grid-loss table, recomputed from the ratings.
import { test } from "node:test";
import assert from "node:assert/strict";
import { gridLoss, gridLossSentence, supplyBars } from "../src/gridBars.ts";

// phase, rating, live on A, live on B, load, headroom
const ROWS = [
  ["load", 3200, 3, 3, 8160, 1440],
  ["derate", 2900, 3, 3, 8160, 540],
  ["psufail", 2900, 2, 3, 8160, -2360],
  ["reload", 3200, 3, 3, 4560, 5040],
  ["rederate", 2900, 3, 3, 4560, 4140],
  ["refail", 2900, 2, 3, 4560, 1240],
] as const;

const loss = (rating: number, a: number, b: number, load: number) =>
  gridLoss({
    gpuZoneGridAWatts: a * rating,
    gpuZoneGridBWatts: b * rating,
    gpuZoneLoadWatts: load,
  });

for (const [phase, rating, a, b, load, headroom] of ROWS) {
  test(`${phase}: headroom ${headroom} W`, () => {
    const l = loss(rating, a, b, load);
    assert.equal(l.headroomW, headroom);
    assert.equal(l.verdict, phase === "psufail" ? "short" : "spare");
    // Grid A holds the failed supply, so losing grid B is the worse loss.
    assert.deepEqual(
      l.bars.filter((x) => x.guarantee).map((x) => x.lost),
      a === b ? ["A", "B"] : ["B"],
    );
  });
}

test("the sentence names the grid whose loss leaves the zone short", () => {
  assert.equal(
    gridLossSentence(loss(2900, 2, 3, 8160)),
    "If grid A is lost, 8,700 W against a load of 8,160 W: 540 W spare. " +
      "If grid B is lost, 5,800 W against a load of 8,160 W: 2,360 W short.",
  );
});

const REGIONS = [1, 2, 3, 4, 5, 6, 7, 8]
  .map((n) => ({ id: `psu-${n}`, grid: n % 2 ? ("A" as const) : ("B" as const) }))
  .concat([{ id: "slot-21", grid: null as never }]);

test("six GPU-zone bars, the failed one empty, none while off", () => {
  const state = {
    powered: true,
    psuWatts: 2900,
    deratingPerPsuWatts: 300,
    failedRegions: ["psu-3"],
  };
  const bars = supplyBars(state, REGIONS);
  assert.deepEqual(bars.map((b) => b.id), ["psu-3", "psu-4", "psu-5", "psu-6", "psu-7", "psu-8"]);
  assert.deepEqual(bars.map((b) => b.liveW), [0, 2900, 2900, 2900, 2900, 2900]);
  assert.ok(bars.every((b) => b.fullW === 3200 && b.ratedW === 2900));
  assert.deepEqual(supplyBars({ ...state, powered: false }, REGIONS), []);
});
