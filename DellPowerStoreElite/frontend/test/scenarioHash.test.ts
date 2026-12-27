// DCI-314: the join page's scenario deep links. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  DEFAULT_SCENARIO,
  initialStep,
  scenarioFromHash,
  scenarioHash,
  shareFromHash,
} from "../src/scenarioHash.ts";

const STATES = ["steady", "power", "join", "mesh", "rebalance", "rebalance", "cutover"].map(
  (phase) => ({ phase }),
);

test("old links still read the default trace at the same cursor", () => {
  assert.equal(scenarioFromHash(""), DEFAULT_SCENARIO);
  assert.equal(scenarioFromHash("#step=5"), DEFAULT_SCENARIO);
  assert.equal(initialStep("#step=5", STATES), 5);
  assert.equal(initialStep("#step=99", STATES), 6);
  assert.equal(initialStep("#phase=rebalance", STATES), 4);
  assert.equal(initialStep("#phase=nope", STATES), null);
  assert.equal(initialStep("", STATES), null);
  assert.equal(initialStep("#anatomy", STATES), null);
});

test("a scenario link carries its own step or phase", () => {
  assert.equal(scenarioFromHash("#scenario=paced-copy"), "paced-copy");
  assert.equal(scenarioFromHash("#scenario=paced-copy&step=6"), "paced-copy");
  assert.equal(initialStep("#scenario=paced-copy&step=6", STATES), 6);
  assert.equal(initialStep("#scenario=paced-copy&phase=cutover", STATES), 6);
  assert.equal(initialStep("#scenario=paced-copy", STATES), null);
});

test("choosing the default writes no scenario part", () => {
  assert.equal(scenarioHash(DEFAULT_SCENARIO), "");
  assert.equal(scenarioHash("paced-copy"), "#scenario=paced-copy");
});

test("a paced link carries the copy's share", () => {
  assert.equal(shareFromHash("#scenario=paced-copy&share=8&step=6"), 8);
  assert.equal(initialStep("#scenario=paced-copy&share=8&step=6", STATES), 6);
  assert.equal(shareFromHash("#scenario=paced-copy"), null);
  assert.equal(shareFromHash("#scenario=paced-copy&share=x"), null);
  assert.equal(shareFromHash("#share=8"), null);
  assert.equal(scenarioHash("paced-copy", 8), "#scenario=paced-copy&share=8");
  assert.equal(scenarioHash(DEFAULT_SCENARIO, 8), "");
});
