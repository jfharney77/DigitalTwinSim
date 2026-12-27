import assert from "node:assert/strict";
import { test } from "node:test";

import { t1CellText, t1PresetText } from "../src/t1Ledger.ts";

test("a build that fits says so", () => {
  assert.equal(
    t1CellText({ allowanceWatts: 270, refused: false, cpuPeakWatts: 182, overBudgetWatts: 0 }),
    "270 W left; processor 182 W, fits",
  );
});

test("a short allowance shows the watts over the rating", () => {
  assert.equal(
    t1CellText({ allowanceWatts: 125, refused: false, cpuPeakWatts: 182, overBudgetWatts: 57 }),
    "125 W left; processor 182 W, 57 W over",
  );
});

test("a refused build names base power", () => {
  assert.equal(
    t1CellText({ allowanceWatts: 25, refused: true, cpuPeakWatts: 65, overBudgetWatts: 40 }),
    "25 W left, under base power; processor 65 W, 40 W over",
  );
});

test("a build with no turbo figure states only the allowance", () => {
  assert.equal(
    t1PresetText({
      supplyName: "360 W Platinum", cpuName: "Core Ultra 7 265", cpuTurboWatts: null,
      cardName: "RTX A1000", allowanceWatts: 220, cell: null,
    }),
    "360 W Platinum, Core Ultra 7 265, RTX A1000: 220 W left; its turbo figure was not read",
  );
});
