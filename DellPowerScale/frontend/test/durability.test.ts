import { test } from "node:test";
import assert from "node:assert/strict";
import { DURABILITY_DEFAULTS, chassisWords, durabilityBody, hoursWords, neighborhoodWords } from "../src/durability.ts";

const POOL = { nodes: 6, drivesPerNode: 20, driveTb: 5, fillPct: 57, nodeAfrPct: 2, reprotectMbpsPerDrive: 5 };

test("the default pool and defaults use the GET", () => {
  assert.equal(durabilityBody(POOL, true, DURABILITY_DEFAULTS), null);
});

test("any change sends the whole body", () => {
  const b = durabilityBody(POOL, true, { ...DURABILITY_DEFAULTS, nodeStyle: "chassis" });
  assert.deepEqual(b, { ...POOL, ...DURABILITY_DEFAULTS, nodeStyle: "chassis" });
  assert.notEqual(durabilityBody({ ...POOL, nodes: 40 }, false, DURABILITY_DEFAULTS), null);
});

test("neighborhoods in words", () => {
  assert.equal(neighborhoodWords([6]), "one neighborhood of 6 nodes");
  assert.equal(neighborhoodWords([20, 20]), "2 neighborhoods of 20 and 20 nodes");
  assert.equal(neighborhoodWords([10, 10, 10, 10]), "4 neighborhoods of 10, 10, 10 and 10 nodes");
});

test("hours a year in words", () => {
  assert.equal(hoursWords(0), "under a minute");
  assert.equal(hoursWords(0.015), "under a minute");
  assert.equal(hoursWords(0.02), "about 1 minute");
  assert.equal(hoursWords(0.5), "about 30 minutes");
  assert.equal(hoursWords(3.2), "about 3 hours");
  assert.equal(hoursWords(null), "–");
});

test("a chassis failure in words", () => {
  assert.match(chassisWords(4), /^All four nodes/);
  assert.match(chassisWords(2), /^Two of each chassis's four nodes/);
  assert.match(chassisWords(1), /costs each neighborhood one node/);
});
