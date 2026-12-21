// DCI-363: the geometry and formatting behind the pack-life chart. Run with
// `npm test` (node --test). The fixture is GET /api/pack-life saved from the
// backend and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  CHART_BOX,
  SERIES_DASH,
  YEAR_TICKS,
  cell,
  describeChart,
  formatYears,
  gain,
  learnPeriod,
  policiesOf,
  polyline,
  seriesPoints,
  seriesSlot,
  tempsOf,
  xOf,
  yOf,
  years2,
} from "../src/packLife.ts";
import type { PackLifeResponse } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/pack-life.json", import.meta.url), "utf8"),
) as PackLifeResponse;
const near = (a: number, b: number, eps = 1e-9) =>
  assert.ok(Math.abs(a - b) <= eps, `${a} is not within ${eps} of ${b}`);

test("the fixture is the table the README prints", () => {
  assert.deepEqual(tempsOf(FX.rows), [35, 40, 45, 50]);
  assert.deepEqual(policiesOf(FX.rows), ["fixed-2.7", "fixed-2.5", "fixed-2.3", "just-enough"]);
  assert.equal(cell(FX.rows, "fixed-2.7", 40)?.yearsOfWriteBack, 6.81);
  assert.equal(cell(FX.rows, "just-enough", 40)?.yearsOfWriteBack, 15.35);
  assert.equal(FX.learnDays, 1);
  assert.equal(cell(FX.rows, "just-enough", 99), null);
});

test("temperatures span the plot from edge to edge", () => {
  const temps = tempsOf(FX.rows);
  near(xOf(35, temps), CHART_BOX.left);
  near(xOf(50, temps), CHART_BOX.width - CHART_BOX.right);
  near(xOf(40, temps) - xOf(35, temps), xOf(50, temps) - xOf(45, temps));
  near(xOf(40, [40]), (CHART_BOX.left + CHART_BOX.width - CHART_BOX.right) / 2);
});

test("years are on a log axis, longer is higher, and nothing leaves the plot", () => {
  near(yOf(YEAR_TICKS[0]), CHART_BOX.height - CHART_BOX.bottom);
  near(yOf(30), CHART_BOX.top);
  near(yOf(2) - yOf(4), yOf(4) - yOf(8), 1e-6);
  assert.ok(yOf(15) < yOf(7));
  near(yOf(0), yOf(2));
  near(yOf(500), yOf(30));
});

test("every served life is inside the axis, so no point is clamped", () => {
  for (const r of [...FX.rows, ...FX.alternative.rows]) {
    assert.ok(r.yearsOfWriteBack >= YEAR_TICKS[0], `${r.policy} at ${r.packC} is under the axis`);
    assert.ok(r.yearsOfWriteBack <= 30, `${r.policy} at ${r.packC} is over the axis`);
  }
});

test("each policy's line has one point per temperature and falls as the pack warms", () => {
  for (const p of policiesOf(FX.rows)) {
    const pts = seriesPoints(FX.rows, p);
    assert.equal(pts.length, 4);
    for (let i = 1; i < pts.length; i++) {
      assert.ok(pts[i].x > pts[i - 1].x);
      assert.ok(pts[i].y > pts[i - 1].y, `${p}: life should fall with temperature`);
    }
    assert.equal(polyline(pts).split(" ").length, 4);
  }
});

test("on the log axis the four lines are parallel: temperature only rescales the calendar", () => {
  const drops = policiesOf(FX.rows).map((p) => {
    const pts = seriesPoints(FX.rows, p);
    return pts[3].y - pts[0].y;
  });
  for (const d of drops) near(d, drops[0], 1.0);
});

test("just enough is the top line at every temperature", () => {
  for (const t of tempsOf(FX.rows)) {
    const top = cell(FX.rows, "just-enough", t)!.yearsOfWriteBack;
    for (const p of ["fixed-2.7", "fixed-2.5", "fixed-2.3"]) {
      assert.ok(top > cell(FX.rows, p, t)!.yearsOfWriteBack);
    }
  }
});

test("a life still running at the end of the calendar prints as a floor", () => {
  assert.equal(formatYears(cell(FX.rows, "just-enough", 40)!), "15.35");
  assert.equal(formatYears(cell(FX.rows, "fixed-2.7", 50)!), "2.47");
  const open = FX.alternative.rows.filter((r) => r.beyondHorizon);
  assert.ok(open.length > 0);
  for (const r of open) assert.equal(formatYears(r), "30+");
});

test("the gain is 2.2 times on the reference pack and a quarter on the maker's chart", () => {
  near(gain(FX.rows, 40, "fixed-2.7")!, 15.35 / 6.81);
  assert.ok(gain(FX.rows, 50, "fixed-2.7")! > 2.2);
  assert.ok(gain(FX.alternative.rows, 50, "fixed-2.7")! < 1.3);
  assert.equal(gain(FX.alternative.rows, 35, "fixed-2.7"), null);
  assert.equal(gain(FX.rows, 99, "fixed-2.7"), null);
});

test("the description names every line, both ends and that these are estimates", () => {
  const d = describeChart(FX.rows);
  for (const want of ["Fixed 2.7 V", "Fixed 2.5 V", "Fixed 2.3 V", "Just enough", "25.51", "5.55", "35", "50", "Estimates"]) {
    assert.ok(d.includes(want), `missing ${want}: ${d}`);
  }
  assert.equal(describeChart([]), "No pack-life figures.");
});

test("four policies get four different dashes", () => {
  assert.equal(new Set(SERIES_DASH).size, 4);
  assert.deepEqual([0, 1, 2, 3, 4].map(seriesSlot), [0, 1, 2, 3, 0]);
});

test("a served life is printed as served, never rounded a second time", () => {
  // 14.15 is 14.146 rounded once; one decimal from it would say 14.2.
  assert.equal(formatYears(cell(FX.rows, "fixed-2.5", 35)!), "14.15");
  assert.equal(years2(7.75), "7.75");
  assert.equal(years2(7.6), "7.60");
  for (const r of FX.rows) assert.equal(Number(formatYears(r)), r.yearsOfWriteBack);
});

test("the charge voltages the panel shortens to two places are not on a rounding edge", () => {
  const shown = [
    FX.leastChargeNewV,
    ...FX.guardRows.map((g) => g.leastChargeNewV),
    ...FX.trajectory.filter((a) => [1, 5, 10].includes(Math.round(a.years))).map((a) => a.chargeVPerCell),
  ];
  assert.ok(shown.length >= 8);
  for (const v of shown) assert.notEqual(Math.round(v * 1000) % 10, 5, `${v} would round either way`);
});

test("the learn period reads as Dell states it", () => {
  assert.equal(learnPeriod(1), "every 24 hours");
  assert.equal(learnPeriod(7), "every 7 days");
  assert.ok(FX.policyBasis.learnDays.includes("24 hours"));
});
