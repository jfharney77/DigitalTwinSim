// DCI-263: the spares panel's pure helpers. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  bestRow,
  crossoverFor,
  crossoverText,
  percent,
  pickCase,
  sparesText,
  verdict,
} from "../src/spares.ts";
import type { SpareCase, SpareCrossover } from "../src/types.ts";

const row = (traysUsed: number, goodput: number) => ({
  traysUsed,
  spares: 18 - traysUsed,
  canRun: 1,
  tauHours: 11,
  waste: 0.015,
  goodput,
});

const week: SpareCase = {
  rateId: "baseline",
  failPerDay: 0.001894,
  repairHours: 72,
  crews: 1,
  rows: [row(18, 0.8842), row(17, 0.9209), row(16, 0.8749), row(15, 0.8213)],
  bestTraysUsed: 17,
  downShares: [0.8983, 0.0919, 0.0089, 0.0008],
};
const quick: SpareCase = {
  ...week,
  repairHours: 4,
  rows: [row(18, 0.9787), row(17, 0.93), row(16, 0.8757), row(15, 0.8214)],
  bestTraysUsed: 18,
};
const crossovers: SpareCrossover[] = [
  { rateId: "baseline", crews: 1, fromTrays: 18, toTrays: 17, repairHours: 41.1, ruleOfThumbHours: 39.1 },
  { rateId: "baseline", crews: 1, fromTrays: 17, toTrays: 16, repairHours: 204.9, ruleOfThumbHours: 175.7 },
  { rateId: "baseline", crews: 2, fromTrays: 17, toTrays: 16, repairHours: null, ruleOfThumbHours: 248.4 },
];

test("a case is picked by all three choices, or not at all", () => {
  assert.equal(pickCase([week, quick], "baseline", 4, 1), quick);
  assert.equal(pickCase([week, quick], "baseline", 72, 1), week);
  assert.equal(pickCase([week, quick], "baseline", 72, 2), null);
  assert.equal(pickCase([week, quick], "three-times", 72, 1), null);
});

test("shares print as percentages to a hundredth of a point", () => {
  assert.equal(percent(0.9209), "92.09%");
  assert.equal(percent(0.0157, 1), "1.6%");
});

test("spares are worded, not numbered from zero", () => {
  assert.equal(sparesText(0), "none held back");
  assert.equal(sparesText(1), "1 held back");
  assert.equal(sparesText(3), "3 held back");
});

test("the best row is the backend's, not recomputed", () => {
  assert.equal(bestRow(week).traysUsed, 17);
  assert.equal(bestRow({ ...week, bestTraysUsed: 99 }).traysUsed, 18);
});

test("the verdict names the best layout and what the other choice gives", () => {
  assert.equal(
    verdict(week),
    "A job on 17 trays, 1 held back, does the most work: 92.09% of the rack. Using all 18 would give 88.42%.",
  );
  assert.equal(
    verdict(quick),
    "A job on 18 trays, none held back, does the most work: 97.87% of the rack. Holding one back would give 93.00%.",
  );
});

test("crossovers read as rounded hours, and say when there is none", () => {
  const first = crossoverFor(crossovers, "baseline", 1, 18);
  assert.equal(crossoverText(first, 18), "One spare starts to pay once a tray takes about 41 hours to come back.");
  assert.equal(
    crossoverText(crossoverFor(crossovers, "baseline", 1, 17), 18),
    "A second spare starts to pay once a tray takes about 205 hours to come back.",
  );
  assert.equal(
    crossoverText(crossoverFor(crossovers, "baseline", 2, 17), 18),
    "A second spare never pays within 2,000 hours.",
  );
  assert.equal(crossoverFor(crossovers, "three-times", 1, 18), null);
  assert.equal(crossoverText(null, 18), "");
});
