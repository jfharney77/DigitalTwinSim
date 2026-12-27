// DCI-268: the drive-health panel's wording and grid geometry.
import { test } from "node:test";
import assert from "node:assert/strict";
import { GRID, cellAt, cheapestSentence, daySummary, oneIn, pct1 } from "../src/driveHealth.ts";

test("sixty cells, fifteen to a node, none overlapping", () => {
  assert.deepEqual(cellAt(0), { x: GRID.left, y: GRID.top, node: 1, bay: 1 });
  assert.equal(cellAt(14).bay, 15);
  assert.equal(cellAt(15).node, 2);
  assert.equal(cellAt(59).node, 4);
  const seen = new Set(Array.from({ length: 60 }, (_, i) => `${cellAt(i).x},${cellAt(i).y}`));
  assert.equal(seen.size, 60);
});

test("small chances read as one in so many", () => {
  assert.equal(oneIn(6.09e-6), "1 in 164,000");
  assert.equal(oneIn(3.52e-7), "1 in 2.8 million");
  assert.equal(oneIn(5.97e-4), "1 in 1,680");
  assert.equal(oneIn(2.0e-8), "1 in 50 million");
  assert.equal(oneIn(0), "never");
  assert.equal(pct1(0.2256), "22.6%");
  assert.equal(pct1(0.00386), "0.39%");
});

test("a day reads out its counts and the alarm", () => {
  const states = "HHHF" + "H".repeat(27) + "F" + "HHHH" + "S" + "H".repeat(23);
  assert.equal(states.length, 60);
  assert.equal(
    daySummary(13, states, false, "lot-B"),
    "Day 13: 57 of 60 drives clean, 2 flagged, 1 SmartFail running. No lot is alarmed.",
  );
  assert.match(daySummary(20, "H".repeat(60), true, "lot-B"), /60 of 60 drives clean\. Lot lot-B is alarmed\./);
});

test("the cheapest policy is said in drives a year", () => {
  assert.equal(
    cheapestSentence(0, "Wait for failure", 0.942, 0.942),
    "Where an unplanned rebuild costs 0 drives, waiting is cheapest: 0.94 drives a year for the chassis.",
  );
  assert.match(cheapestSentence(1, "Retire when a flag grows", 1.511, 1.884), /costs one drive, "retire when a flag grows" is cheapest: 1\.51 drives a year for the chassis, against 1\.88 waiting\./);
});
