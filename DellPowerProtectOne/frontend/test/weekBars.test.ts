// DCI-373: the week panel's arithmetic and sentences. Run with `npm test`
// (node --test). The answer is saved from /api/week (less the asset list) and
// kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  axisHours,
  barRows,
  barsSummary,
  fmtGb,
  fmtH,
  nightLabel,
  pickPlan,
  planVerdict,
  scheduleResult,
  worstNightGap,
} from "../src/weekBars.ts";
import type { WeekResponse } from "../src/types.ts";

const data = JSON.parse(
  readFileSync(new URL("./fixtures/week.json", import.meta.url), "utf8"),
) as WeekResponse;

test("nine plans, one axis", () => {
  assert.equal(data.plans.length, 9);
  assert.equal(axisHours(data), 9);
  assert.throws(() => pickPlan(data, "every-asset", "by-moonlight"), /no plan/);
  assert.equal(fmtH(5.8945), "5.89 h");
  assert.equal(fmtGb(2758.639), "2,759 GB");
  // The longest any night's LPT schedule stands over its own bound: 3 minutes.
  assert.equal(worstNightGap(data), 0.0501);
});

test("every bar is inside the axis, its work and its longest job inside the bar", () => {
  const axis = axisHours(data);
  for (const plan of data.plans) {
    for (const row of barRows(plan, axis, data.streams)) {
      assert.ok(row.makespan > 0 && row.makespan <= 1, plan.id);
      assert.ok(row.work <= row.makespan + 1e-9 && row.job <= row.makespan + 1e-9, plan.id);
    }
  }
});

test("all on Sunday overruns the window and says by how much", () => {
  const plan = pickPlan(data, "every-asset", "one-night");
  assert.equal(
    planVerdict(plan, data.windowH),
    "Busiest night 8.55 h, on Sunday; quietest 0.25 h. That is 2.65 h over the floor of 5.89 h. " +
      "It runs 0.55 h past the 8 h window.",
  );
  const rows = barRows(plan, 9, data.streams);
  assert.deepEqual(rows.map((r) => r.overWindow), [true, false, false, false, false, false, false]);
  assert.equal(rows[0].label, "8.55 h, set by the work: 240 jobs on 16 streams");
  assert.equal(scheduleResult(plan), "2.65 h over the floor");
});

test("even bytes leave nights from 3.11 to 5.89 hours, and the limiter is named", () => {
  const plan = pickPlan(data, "every-asset", "by-bytes");
  assert.equal(
    planVerdict(plan, data.windowH),
    "Busiest night 5.89 h, on Sunday; quietest 3.11 h. That is the floor: NAS share nas-003 (2,759 GB) " +
      "takes 5.89 h on one stream, so no placement of these jobs makes the busiest night shorter. " +
      "Every night fits the 8 h window.",
  );
  assert.equal(
    nightLabel(plan.nights[0], data.streams),
    "5.89 h, set by the full of NAS share nas-003 (2,759 GB)",
  );
  assert.equal(scheduleResult(plan), "At the floor");
  assert.match(barsSummary(plan, data.streams), /^Sunday 5\.89 h, set by the full of NAS share nas-003/);
});

test("slicing and databases-only both end on the largest database", () => {
  for (const mode of ["nas-sliced", "databases-only"]) {
    const plan = pickPlan(data, mode, "by-hours");
    assert.ok(plan.atFloor);
    assert.match(planVerdict(plan, data.windowH), /database db-008 \(1,242 GB\) takes 2\.65 h on one stream/);
  }
  const sliced = pickPlan(data, "nas-sliced", "by-hours");
  assert.equal(fmtH(sliced.quietestH), "2.35 h");
});
