// DCI-344: the read-out's wording. Run with `npm test` (node --test).
import { test } from "node:test";
import assert from "node:assert/strict";
import { breakEvenText, hours, percent, verdict } from "../src/nicFault.ts";

test("hours and percent format to one decimal", () => {
  assert.equal(hours(2.4), "2.4 h");
  assert.equal(hours(22.5), "22.5 h");
  assert.equal(hours(0), "0.0 h");
  assert.equal(hours(0.05), "3 min");
  assert.equal(percent(0.2), "20.0%");
  assert.equal(percent(0.230769231), "23.1%");
});

test("a break-even window reads as never, at once, or a time", () => {
  assert.equal(breakEvenText(null), "never: nothing is lost on seven ports");
  assert.equal(breakEvenText(0), "at once: rebuilding already costs as much");
  assert.equal(breakEvenText(2.5), "after 2.5 h");
});

const rows = (d: number, s: number, t: number, spare = true) => [
  { id: "degrade" as const, costH: d, available: true },
  { id: "spare" as const, costH: s, available: spare },
  { id: "tray" as const, costH: t, available: true },
];

test("the verdict names the cheapest choice and both costs", () => {
  assert.equal(
    verdict({ best: "spare", lossRate: 0.2, choices: rows(2.4, 0.5, 4.5) }),
    "Restarting on a spare node costs least: 0.5 h against 2.4 h on seven ports.",
  );
  assert.equal(
    verdict({ best: "degrade", lossRate: 0, choices: rows(0, 0.5, 4.5) }),
    "Running on seven ports costs nothing until the window.",
  );
  assert.equal(
    verdict({ best: "degrade", lossRate: 0.2, choices: rows(0.2, 0.5, 4.5) }),
    "Running on seven ports until the window costs least: 0.2 h of job time.",
  );
  assert.equal(
    verdict({ best: "tray", lossRate: 0.2, choices: rows(9.6, 0.5, 4.5, false) }),
    "Stopping for the tray swap now costs least: 4.5 h against 9.6 h on seven ports.",
  );
});
