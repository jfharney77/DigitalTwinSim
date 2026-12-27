// TI-111: the arithmetic behind the roofline chart. Run with `npm test`
// (node --test). The roofs are saved from the API and kept current by
// backend/tests/test_roofline.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  CHART,
  boundBy,
  formatIntensity,
  intensityOf,
  ridge,
  roofGflops,
  roofPath,
  socketRatio,
  xAt,
  yAt,
} from "../src/rooflineMath.ts";
import type { Roofline } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/roofline.json", import.meta.url), "utf8"),
) as Roofline;
const [r770, ap, mrdimm] = FX.roofs;
const near = (a: number, b: number, eps = 0.01) =>
  assert.ok(Math.abs(a - b) <= eps, `${a} is not within ${eps} of ${b}`);

test("the ridges are the engine's", () => {
  near(ridge(r770), 16.8);
  near(ridge(ap), 16.67);
  near(ridge(mrdimm), 12.12);
  for (const r of FX.roofs) near(ridge(r), r.ridgeFlopPerByte);
});

test("the AP over the R770 stays between 1.48 and 1.51 at equal clocks", () => {
  for (let e = -200; e <= 200; e++) {
    const ratio = socketRatio(ap, r770, intensityOf(e / 100));
    assert.ok(ratio >= 1.48 && ratio <= 1.51, `${ratio} at 10^${e / 100}`);
  }
});

test("a faster R770 clock moves its flat roof and its ridge, not its slope", () => {
  near(socketRatio(ap, r770, 0.1, 3), 1.5);
  near(socketRatio(ap, r770, 100, 3), 0.99);
  near(ridge(r770, 3), 25.2);
  assert.equal(roofGflops(r770, 1, 3), roofGflops(r770, 1));
});

test("the axes are logarithmic and every roof stays inside the box", () => {
  near(xAt(CHART.minI), CHART.left);
  near(xAt(CHART.maxI), CHART.right);
  near(yAt(CHART.minG), CHART.bottom);
  near(yAt(CHART.maxG), CHART.top);
  near(xAt(1) - xAt(0.1), xAt(10) - xAt(1), 1e-9);
  // Only the R770's clock has a slider; the others draw at their own.
  for (const r of FX.roofs) {
    for (const clock of r === r770 ? [1.5, 3] : [r.clockGhz]) {
      const nums = roofPath(r, clock).match(/[\d.]+/g)!.map(Number);
      assert.equal(nums.length, 6);
      for (let k = 0; k < 6; k += 2) {
        assert.ok(nums[k] >= CHART.left - 0.01 && nums[k] <= CHART.right + 0.01);
        assert.ok(nums[k + 1] >= CHART.top && nums[k + 1] <= CHART.bottom);
      }
    }
  }
});

test("the readout says which limit each socket is against", () => {
  assert.equal(boundBy(ap, r770, 0.1, 2), "both sockets are limited by memory");
  assert.equal(boundBy(ap, r770, 50, 2), "both sockets are limited by arithmetic");
  assert.equal(boundBy(ap, r770, 16.7, 2), "the AP is limited by arithmetic, the R770 by memory");
  assert.equal(formatIntensity(FX.triadFlopPerByte), "0.083");
});
