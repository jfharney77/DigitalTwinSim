import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { clampCalls, day } from "../src/dayPlan.ts";

const fixture = JSON.parse(
  readFileSync(new URL("./day_fixture.json", import.meta.url), "utf8"),
);

test("the panel's sums match the Python module", () => {
  assert.ok(fixture.rows.length >= 18);
  for (const row of fixture.rows) {
    const got = day(fixture.published, row.callsH, row.anc, row.hours) as Record<string, unknown>;
    for (const [key, value] of Object.entries(row)) {
      const mine = got[key];
      if (typeof value === "number") {
        assert.ok(
          Math.abs((mine as number) - value) <= 1e-6 * Math.max(1, Math.abs(value)),
          `${row.callsH} of ${row.hours} h, anc ${row.anc}: ${key} ${mine} vs ${value}`,
        );
      } else {
        assert.equal(mine, value, `${row.callsH} of ${row.hours} h: ${key}`);
      }
    }
  }
});

test("the default day is 165.4 mAh and 4.5 days", () => {
  const d = day(fixture.published, 4, true, 8);
  assert.equal(d.mah.toFixed(1), "165.4");
  assert.equal((d.daysPerCharge as number).toFixed(1), "4.5");
  assert.equal((d.quickChargeShareOfDayPct as number).toFixed(0), "68");
});

test("more calls never lengthen a charge, and ANC never does", () => {
  let last = Infinity;
  for (let c = 0; c <= 8; c += 0.5) {
    const days = day(fixture.published, c, true, 8).daysPerCharge as number;
    assert.ok(days < last);
    last = days;
    assert.ok(day(fixture.published, c, true, 8).mah > day(fixture.published, c, false, 8).mah);
  }
});

test("calls are clamped to the hours worn", () => {
  assert.equal(clampCalls(9, 8), 8);
  assert.equal(clampCalls(-1, 8), 0);
  assert.equal(clampCalls(3, 8), 3);
});
