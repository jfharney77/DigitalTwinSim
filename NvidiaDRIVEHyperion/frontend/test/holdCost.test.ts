// DCI-354: the hold-cost table's wording. The rows are the backend's answer
// (GET /api/holdcost), copied here; backend/tests/test_hold_cost.py pins them.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  barFraction,
  errorText,
  headwayText,
  lateralText,
  percentText,
  shareText,
} from "../src/holdCost.ts";

const straight = { errorKind: "lateral", errorMm: 0, atBudgetMm: 0, ofMm: 800, share: 0, shareAtBudget: 0 } as const;
const curve = { errorKind: "lateral", errorMm: 0.072, atBudgetMm: 0.333, ofMm: 800, share: 0.00009, shareAtBudget: 0.000417 } as const;
const change = { errorKind: "lateral", errorMm: 0.622, atBudgetMm: 2.879, ofMm: 800, share: 0.000777, shareAtBudget: 0.003598 } as const;
const lead = { errorKind: "headway", errorMm: 3000, atBudgetMm: 5000, ofMm: 50000, share: 0.06, shareAtBudget: 0.1 } as const;

test("sideways error is in millimetres, to the precision that shows it", () => {
  assert.equal(lateralText(0), "0 mm");
  assert.equal(errorText(curve, "hold", 25), "0.07 mm");
  assert.equal(errorText(curve, "budget", 25), "0.33 mm");
  assert.equal(errorText(change, "hold", 25), "0.62 mm");
  assert.equal(errorText(change, "budget", 25), "2.9 mm");
});

test("lost gap is in metres and in seconds of following time", () => {
  assert.equal(headwayText(3000, 25), "3.0 m, 0.12 s");
  assert.equal(errorText(lead, "hold", 25), "3.0 m, 0.12 s");
  assert.equal(errorText(lead, "budget", 25), "5.0 m, 0.20 s");
});

test("each share names what it is a share of", () => {
  assert.equal(shareText(straight, "hold"), "0% of the 800 mm beside the car");
  assert.equal(shareText(curve, "hold"), "under 0.01% of the 800 mm beside the car");
  assert.equal(shareText(change, "hold"), "0.08% of the 800 mm beside the car");
  assert.equal(shareText(change, "budget"), "0.36% of the 800 mm beside the car");
  assert.equal(shareText(lead, "hold"), "6% of the 50 m gap");
  assert.equal(shareText(lead, "budget"), "10% of the 50 m gap");
  assert.equal(percentText(0.5), "50%");
});

test("the bar is the share itself, so sideways rows stay near nothing", () => {
  assert.equal(barFraction(lead.share), 0.06);
  assert.ok(barFraction(change.shareAtBudget) < 0.004);
  assert.equal(barFraction(2), 1);
});
