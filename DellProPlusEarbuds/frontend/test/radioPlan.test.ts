import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  distanceAt,
  dropoutsPerMin,
  findCase,
  marginAt,
  metres,
  rateText,
  stripWindow,
} from "../src/radioPlan.ts";

const { response, rows } = JSON.parse(
  readFileSync(new URL("./radio_fixture.json", import.meta.url), "utf8"),
);
const near = (a: number, b: number, rel = 1e-4) =>
  assert.ok(Math.abs(a - b) <= rel * Math.max(1e-9, Math.abs(b)), `${a} is not ${b}`);

test("margin, rate and range match the Python module", () => {
  assert.ok(rows.length > 40);
  for (const r of rows) {
    const c = findCase(response, r.motion, r.bufferMs, r.looks);
    const margin = marginAt(response, r.distanceM, r.bodyDb);
    near(margin, r.marginDb, 1e-3);
    const rate = dropoutsPerMin(response, c, r.marginDb);
    if (r.dropoutsPerMin === null) assert.equal(rate, null);
    else near(rate!, r.dropoutsPerMin, 1e-3);
    near(distanceAt(response, c.neededDb, r.bodyDb), r.rangeM);
  }
});

test("a fade in the strip keeps its length when the edge cuts it", () => {
  // Ten steps a second; below -5 dB from 0.15 s to 0.75 s.
  const db = [0, 0, -10, -10, -10, -10, -10, -10, 0, 0, 0];
  const { strip, lengths } = stripWindow(db, 10, 1, 0.5, 5);
  assert.equal(strip.fades.length, 1);
  near(lengths[0], 0.6);
  assert.equal(strip.fades[0].end, 0.5);
});

test("slower movement stretches the same fades", () => {
  const db = [0, 0, -20, 0, 0, 0, 0];
  const fast = stripWindow(db, 1, 10, 0.2, 10).lengths[0];
  const slow = stripWindow(db, 1, 2.5, 0.2, 10).lengths[0];
  near(slow / fast, 4);
});

test("rates and distances read plainly", () => {
  assert.equal(rateText(58.7), "about 59 dropouts a minute");
  assert.equal(rateText(1), "about 1.0 dropouts a minute");
  assert.equal(rateText(0.1), "about one dropout every 10 minutes");
  assert.equal(rateText(0.37), "about one dropout every 2.7 minutes");
  assert.equal(rateText(1e-9), "less than one dropout in ten hours");
  assert.match(rateText(null), /no link/);
  assert.equal(metres(8.27), "8.3 m");
  assert.equal(metres(25.8), "26 m");
});
