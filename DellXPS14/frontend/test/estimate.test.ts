// DCI-375: the frontend's estimator against the backend's. Run with
// `npm test` (node --test). The fixture is GET /api/day and GET /api/estimate
// as served, kept current by backend/tests/test_estimate.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  TYPICAL_TAU_MIN,
  daySteps,
  ewmaDraws,
  fmtRuntime,
  hoursAt,
  typicalHours,
} from "../src/estimate.ts";
import type { Stretch } from "../src/estimate.ts";

interface Column { tauMinutes: number; drawWatts: number; hours: number | null }
interface Day {
  trace: (Stretch & { phase: string; hoursRemaining: number })[];
  estimate: { typicalTauMinutes: number; tausMinutes: number[]; rows: { columns: Column[] }[] };
}
const days = JSON.parse(
  readFileSync(new URL("./fixtures/estimate.json", import.meta.url), "utf8"),
) as Record<string, Day>;

// The backend rounds hours to two places and draws to three, and the trace
// carries the charge to three, so agreement is to half a unit in the last
// served place plus the charge's rounding.
const near = (a: number | null, b: number | null, tol: number, what: string) => {
  if (a === null || b === null) return assert.equal(a, b, what);
  assert.ok(Math.abs(a - b) <= tol + 1e-4 * Math.abs(b), `${what}: ${a} vs ${b}`);
};

test("every column of the backend's table, on three days", () => {
  assert.deepEqual(Object.keys(days), ["xps14", "xps13", "xps14+hot-bag"]);
  for (const [name, day] of Object.entries(days)) {
    assert.equal(day.estimate.typicalTauMinutes, TYPICAL_TAU_MIN);
    for (const [c, tau] of day.estimate.tausMinutes.entries()) {
      const draws = ewmaDraws(day.trace, tau);
      const hours = typicalHours(day.trace, tau);
      day.estimate.rows.forEach((row, i) => {
        near(draws[i], row.columns[c].drawWatts, 0.00051, `${name} draw tau=${tau} step ${i}`);
        near(hours[i], row.columns[c].hours, 0.0051, `${name} hours tau=${tau} step ${i}`);
      });
    }
  }
});

test("no averaging is the trace's own figure", () => {
  for (const day of Object.values(days)) {
    typicalHours(day.trace, 0).forEach((h, i) => near(h, day.trace[i].hoursRemaining, 0.0051, `step ${i}`));
  }
});

test("the XPS 14's day reads as the README's table", () => {
  const one = (tau: number) => typicalHours(days.xps14.trace, tau).map((h) => h!.toFixed(1));
  assert.deepEqual(one(0), ["38.9", "2.0", "21.3", "9.9", "1.4", "2.1", "17.8", "395.3"]);
  assert.deepEqual(one(30), ["38.9", "32.2", "24.2", "11.3", "10.1", "7.4", "10.2", "395.3"]);
});

test("a constant draw averages to itself and nothing drawn gives no figure", () => {
  const flat = [1, 2, 3].map((d) => ({ systemWatts: 4, durationSeconds: d * 900, batteryWhRemaining: 40 }));
  assert.deepEqual(ewmaDraws(flat, 30), [4, 4, 4]);
  assert.deepEqual(typicalHours(flat, 30), [10, 10, 10]);
  assert.equal(hoursAt(10, 0), null);
  assert.equal(hoursAt(-1, 2), 0);
});

test("hours below two days, days above; the night is left off the chart", () => {
  assert.equal(fmtRuntime(17.79), "17.8 h");
  assert.equal(fmtRuntime(395.33), "16.5 days");
  assert.equal(fmtRuntime(null), "—");
  assert.equal(daySteps(days.xps14.trace).length, 7);
  assert.equal(daySteps(days["xps14+hot-bag"].trace).length, 7);
});
