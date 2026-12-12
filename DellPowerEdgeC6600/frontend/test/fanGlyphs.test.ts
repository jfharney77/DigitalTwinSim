// DCI-196: the arithmetic behind ChassisView's fan bar. Run with `npm test`
// (node --test). The trace is saved from the engine and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { airLossOnStep, requestTicks, setBy, supplyFill, tickLabels, winnerCost } from "../src/fanGlyphs.ts";
import type { PowerOnState } from "../src/types.ts";

const trace = JSON.parse(
  readFileSync(new URL("./fixtures/poweron.json", import.meta.url), "utf8"),
) as PowerOnState[];
const BAR = { x: 10, w: 50 };

test("step 1 is a four-way tie at standby: no one sled sets the fans", () => {
  const ticks = requestTicks(trace[1], BAR);
  assert.deepEqual(ticks.map((t) => t.percent), [22, 22, 22, 22]);
  assert.deepEqual(tickLabels(ticks).map((l) => l.text), ["1·2·3·4"]);
  assert.equal(winnerCost(trace[1]).watts, 0);
  assert.equal(setBy(trace[1]), "Shared fans 22 %, 4 sleds tie");
});

test("step 5: sled 3 wins and alone causes 21 W", () => {
  const ticks = requestTicks(trace[5], BAR);
  assert.equal(ticks.length, 4);
  assert.deepEqual(ticks.filter((t) => t.winner).map((t) => t.sled), [3]);
  assert.equal(ticks[2].x, 10 + 50 * 0.75);
  assert.deepEqual(winnerCost(trace[5]), { watts: 21, label: "sled 3 causes 21 W of fan" });
  assert.equal(airLossOnStep(trace[4], trace[5]), null);
});

test("step 6: sleds 1, 2 and 4 lose 12 points of airflow and the counter stays 0", () => {
  assert.deepEqual(airLossOnStep(trace[5], trace[6]), { sleds: [1, 2, 4], points: 12 });
  assert.equal(trace[6].neighboursDisturbed, 0);
});

test("step 7: the removed sled has no tick, and no air is lost again", () => {
  assert.deepEqual(requestTicks(trace[7], BAR).map((t) => t.sled), [1, 2, 4]);
  assert.equal(airLossOnStep(trace[6], trace[7]), null);
});

test("the supply bar stays below one supply on every step", () => {
  for (const s of trace) assert.ok(supplyFill(s) < 0.5, `step ${s.step}`);
  assert.equal(supplyFill(trace[5]), 43.1 / 200);
});
