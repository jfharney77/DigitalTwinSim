// DCI-253: the arithmetic behind the power-cap page. Run with `npm test`.
// The fixture is GET /api/cap at level 3, saved by
// backend/tests/test_frontend_fixture.py and kept equal to the backend.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  DEFAULT_CHOICE, capHash, capsOf, describe, findRow, parseCapHash, snapCap, socketBars, versus, workloadOf,
} from "../src/capBars.ts";
import type { CapResponse } from "../src/types.ts";

const cap = JSON.parse(
  readFileSync(new URL("./fixtures/cap.json", import.meta.url), "utf8"),
) as CapResponse;
const caps = capsOf(cap.grid);

test("the grid runs from 500 to 1,400 W in 50 W steps", () => {
  assert.equal(caps[0], 500);
  assert.equal(caps[caps.length - 1], 1400);
  assert.ok(caps.every((c, i) => i === 0 || c - caps[i - 1] === 50));
});

test("every choice the controls can make names exactly one row", () => {
  for (const workload of ["even", "interleaved", "hot-shard"] as const)
    for (const policy of ["even", "by-load"] as const)
      for (const capWatts of caps) {
        const rows = cap.grid.filter(
          (g) => g.capWatts === capWatts && g.policy === policy && workloadOf(g) === workload,
        );
        assert.equal(rows.length, 1);
        assert.equal(findRow(cap.grid, { capWatts, policy, workload }), rows[0]);
      }
});

test("the default choice is the even cap that slows the hot socket", () => {
  const row = findRow(cap.grid, DEFAULT_CHOICE)!;
  assert.equal(row.serviceLevel, 0.4615);
  const bars = socketBars(row, cap.fullWatts);
  assert.deepEqual(bars.map((b) => b.clockLabel), ["84%", "84%", "84%", "84%"]);
  assert.deepEqual(bars.map((b) => b.wattsLabel), ["250 W", "250 W", "250 W", "250 W"]);
  assert.deepEqual(bars.map((b) => b.hot), [false, false, false, true]);
  assert.deepEqual(bars.map((b) => b.pacing), [false, false, false, true]);
});

test("by load: socket 4 at full clock, three at the floor", () => {
  const row = findRow(cap.grid, { capWatts: 1000, policy: "by-load", workload: "hot-shard" })!;
  const bars = socketBars(row, cap.fullWatts);
  assert.deepEqual(bars.map((b) => b.wattsLabel), ["116 W", "116 W", "116 W", "350 W"]);
  assert.deepEqual(bars.map((b) => b.atFloor), [true, true, true, false]);
  assert.equal(bars[3].clock, 1);
  assert.equal(bars[3].watts, 1);
  assert.ok(Math.abs(bars[0].watts - 116 / 350) < 1e-9);
  assert.equal(row.wattsUsed, 698);
  assert.equal(row.wattsUnused, 302);
});

test("even load marks no socket hot and every socket paces", () => {
  const row = findRow(cap.grid, { capWatts: 800, policy: "even", workload: "even" })!;
  const bars = socketBars(row, cap.fullWatts);
  assert.ok(bars.every((b) => !b.hot && b.pacing));
});

test("the gain by load over even, at the caps the spec tables", () => {
  const gain = (capWatts: number) => versus(cap.grid, { capWatts, policy: "even", workload: "hot-shard" })!.gainPercent;
  assert.deepEqual([1400, 1200, 1000, 800, 700, 600].map(gain), [0, 3.5, 8.4, 16.1, 22.2, 22.0]);
  // Served from unrounded service levels, so the page and the table agree.
  assert.deepEqual(cap.hotTable.map((r) => r.gainPercent), [0, 3.5, 8.4, 16.1, 22.2, 22.0]);
  assert.equal(versus(cap.grid, { capWatts: 1000, policy: "even", workload: "even" })!.gainPercent, 0);
});

test("a link carries a choice and comes back as the same choice", () => {
  const choice = { capWatts: 700, policy: "by-load", workload: "hot-shard" } as const;
  assert.equal(capHash(choice), "#cap=700,by-load,hot-shard");
  assert.deepEqual(parseCapHash(capHash(choice), caps), choice);
  assert.equal(parseCapHash("#cap", caps), null);
  assert.equal(parseCapHash("#cap=700,greedy,even", caps), null);
  assert.equal(parseCapHash("#cap=9999,even,even", caps)!.capWatts, 1400);
  assert.equal(parseCapHash("#cap=120,even,even", caps)!.capWatts, 500);
});

test("snapping picks the nearest served cap", () => {
  assert.equal(snapCap(1010, caps), 1000);
  assert.equal(snapCap(1030, caps), 1050);
  assert.equal(snapCap(0, caps), 500);
});

test("the description names every socket and says estimates", () => {
  const text = describe(findRow(cap.grid, { capWatts: 700, policy: "by-load", workload: "hot-shard" })!);
  assert.match(text, /Power cap 700 W/);
  assert.match(text, /socket 4 at 100% clock and 350 W/);
  assert.match(text, /split by load/);
  assert.match(text, /Estimates\.$/);
});

test("every worked step is also a grid row with the same numbers", () => {
  for (const step of cap.steps) {
    const row = findRow(cap.grid, { capWatts: step.capWatts, policy: step.policy, workload: workloadOf(step) })!;
    assert.deepEqual(row.sockets, step.sockets);
    assert.equal(row.serviceLevel, step.serviceLevel);
  }
});
