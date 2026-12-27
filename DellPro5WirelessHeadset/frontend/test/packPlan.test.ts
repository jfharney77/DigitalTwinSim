import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { plan, secondYears } from "../src/packPlan.ts";

const fixture = JSON.parse(
  readFileSync(new URL("./plan_fixture.json", import.meta.url), "utf8"),
);
const headsets = new Map(fixture.headsets.map((h: { id: string }) => [h.id, h]));

test("the panel's sums match the Python module", () => {
  assert.ok(fixture.rows.length > 8);
  for (const row of fixture.rows) {
    const { headset, callH, listenH, anc, second, ...want } = row;
    const got = plan(headsets.get(headset), callH, listenH, anc, fixture.assumptions);
    for (const [key, value] of Object.entries(want)) {
      const mine = (got as Record<string, unknown>)[key];
      if (typeof value === "number") {
        assert.ok(
          Math.abs((mine as number) - value) <= 1e-6 * Math.max(1, Math.abs(value)),
          `${headset} ${callH}+${listenH} ${anc}: ${key} ${mine} vs ${value}`,
        );
      } else {
        assert.equal(mine, value, `${headset} ${callH}+${listenH} ${anc}: ${key}`);
      }
    }
  }
});

test("the second estimate matches the Python bisection", () => {
  let checked = 0;
  for (const row of fixture.rows) {
    for (const rest of fixture.second.rests) {
      const want = row.second[rest.id];
      const got = secondYears(
        row.cyclesPerYear,
        rest.calCoef,
        fixture.second,
        fixture.assumptions.endOfLife,
      );
      if (want === null) assert.equal(got, null);
      else assert.ok(Math.abs((got as number) - want) < 1e-9, `${row.headset}: ${got} vs ${want}`);
      checked += 1;
    }
  }
  assert.ok(checked > 16);
});

test("more calls never lengthen the pack's life", () => {
  const h = headsets.get("wl527");
  let last = Infinity;
  for (let callH = 0; callH <= 80; callH += 5) {
    const years = plan(h, callH, 20, "on", fixture.assumptions).yearsToEnd;
    assert.ok(years < last);
    last = years;
  }
});
