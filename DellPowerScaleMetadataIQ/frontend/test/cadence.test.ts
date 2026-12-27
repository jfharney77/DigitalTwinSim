// DCI-328: the arithmetic behind the cadence panel. Run with `npm test`
// (node --test). The fixture is saved from backend/app/cadence.py and kept
// current by backend/tests/test_cadence.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  PERIOD_STOPS,
  ageBands,
  bandText,
  budgetText,
  fleetSentence,
  gapText,
  min1,
  nearestStop,
  pct1,
  periodText,
} from "../src/cadence.ts";
import type { BandCluster, BandFleet } from "../src/cadence.ts";

interface Plan {
  inputs: { period: number; beta: number; w: number };
  clusters: BandCluster[];
  fleet: BandFleet[];
}
interface Part {
  id: string;
  rateTimesAgeK: number;
  uniqueK: number;
}
const { plans, stale } = JSON.parse(
  readFileSync(new URL("./fixtures/cadence.json", import.meta.url), "utf8"),
) as { plans: Record<string, Plan>; stale: { parts: Part[] } };
const dell = plans["30"];
const fleetOf = (p: Plan, id: string) => p.fleet.find((f) => f.id === id)!;

test("a band runs from one cycle to one cycle plus one period", () => {
  for (const plan of Object.values(plans)) {
    const bands = ageBands(plan.clusters, undefined);
    assert.equal(bands.length, 3);
    bands.forEach((b, i) => {
      const c = plan.clusters[i];
      assert.equal(b.from, c.cycleMinutes);
      assert.equal(b.to, c.worstAgeMinutes);
      assert.ok(Math.abs(b.to - b.from - plan.inputs.period) < 0.011);
      assert.ok(Math.abs(b.mean - (b.from + b.to) / 2) < 0.011);
    });
  }
});

test("every band sits on one axis and inside it", () => {
  for (const plan of Object.values(plans)) {
    for (const f of plan.fleet) {
      const bands = ageBands(plan.clusters, f);
      assert.equal(bands.length, 4);
      assert.equal(bands[3].id, "fleet");
      for (const b of bands) {
        assert.ok(b.leftPct >= 0 && b.leftPct + b.widthPct <= 100.05, `${f.id} ${b.id}`);
        assert.ok(b.meanPct >= b.leftPct && b.meanPct <= b.leftPct + b.widthPct + 0.05);
      }
      assert.equal(Math.max(...bands.map((b) => b.leftPct + b.widthPct)), 100);
    }
  }
});

test("at Dell's 30 minutes", () => {
  const bands = ageBands(dell.clusters, fleetOf(dell, "staggered"));
  assert.equal(bandText(bands[0]), "3.1 to 33.1 min, 18.1 on average");
  assert.equal(bandText(bands[3]), "23.0 to 33.1 min, 28.1 on average");
  assert.equal(bandText(ageBands(dell.clusters, fleetOf(dell, "aligned"))[3]),
    "3.1 to 33.1 min, 18.1 on average");
  // Staggered, the fleet's band starts two thirds of the way along.
  assert.ok(bands[3].leftPct > 65 && bands[3].leftPct < 75);
});

test("aligned is youngest, staggered oldest, at every period", () => {
  for (const plan of Object.values(plans)) {
    const [a, i, s] = ["aligned", "independent", "staggered"].map(
      (id) => fleetOf(plan, id).meanAgeMinutes,
    );
    assert.ok(a < i && i < s);
  }
  assert.equal(
    fleetSentence(dell.fleet, "aligned"),
    "An answer across all three clusters is 18.1 minutes old on average, the youngest any arrangement gives.",
  );
  assert.equal(
    fleetSentence(dell.fleet, "staggered"),
    "An answer across all three clusters is 28.1 minutes old on average, 10.0 more than with the schedules aligned.",
  );
  assert.equal(fleetSentence(dell.fleet, "nope"), "");
});

test("the job share against the budget", () => {
  const ams = dell.clusters[0];
  assert.equal(budgetText(ams, 0.1), "10.2% of the time, over the budget until 30.5 min");
  assert.equal(budgetText(ams, 0.15), "10.2% of the time, inside the budget");
  assert.equal(budgetText(plans["240"].clusters[0], 0.1), "1.4% of the time, inside the budget");
  assert.equal(pct1(plans["5"].clusters[1].jobShare), "60.3%");
});

test("what rate times age misses on the stale step", () => {
  const [ams, aus, sgp] = stale.parts;
  assert.deepEqual([ams.rateTimesAgeK, ams.uniqueK], [865, 420173]);
  assert.equal(gapText(ams.rateTimesAgeK, ams.uniqueK), "486 times more");
  assert.equal(gapText(aus.rateTimesAgeK, aus.uniqueK), "1% fewer");
  assert.equal(gapText(sgp.rateTimesAgeK, sgp.uniqueK), "4% fewer");
  assert.equal(gapText(20, 20), "the same");
  assert.equal(gapText(0, 0), "the same");
  assert.equal(gapText(100, 250), "2.5 times more");
});

test("the slider's stops and their words", () => {
  assert.equal(PERIOD_STOPS[nearestStop(30)], 30);
  assert.equal(PERIOD_STOPS[nearestStop(31)], 30);
  assert.equal(PERIOD_STOPS[nearestStop(5000)], 1440);
  assert.deepEqual([...PERIOD_STOPS].sort((a, b) => a - b), PERIOD_STOPS);
  assert.equal(periodText(30), "30 minutes");
  assert.equal(periodText(60), "1 hour");
  assert.equal(periodText(90), "1 h 30 min");
  assert.equal(periodText(1440), "24 hours");
  assert.equal(min1(3.04), "3.0");
});
