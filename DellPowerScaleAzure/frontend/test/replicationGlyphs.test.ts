// DCI-280: the arithmetic behind HybridView's pipe, seed gauge, 24-hour ring
// and lock. Run with `npm test` (node --test). The trace is saved from the
// engine and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  arcPath,
  gaugeShown,
  glyphSummary,
  hoursLabel,
  lockShown,
  nightlyTb,
  pipeFill,
  ringArcs,
  ringShown,
  seedFill,
} from "../src/replicationGlyphs.ts";

const { arithmetic: A, trace, failover } = JSON.parse(
  readFileSync(new URL("./fixtures/replication.json", import.meta.url), "utf8"),
);

test("the pipe carries 8 of 10 Gb/s while a sync runs and is empty otherwise", () => {
  const busy = trace.filter((s: any) => pipeFill(s, A).usedFrac > 0).map((s: any) => s.step);
  assert.deepEqual(busy, [5, 6, 7, 9]);
  for (const i of busy) {
    assert.deepEqual(pipeFill(trace[i], A), { usedFrac: 0.8, spareFrac: 0.2, usedGbps: 8, spareGbps: 2 });
  }
  assert.deepEqual(pipeFill(trace[8], A), { usedFrac: 0, spareFrac: 0, usedGbps: 0, spareGbps: 0 });
});

test("the gauge is half full at 15 h and full at 30 h, and never overfills", () => {
  assert.deepEqual(seedFill(trace[4], A), { frac: 0, hours: 0, shownTb: 0, overflowTb: 0 });
  assert.deepEqual(seedFill(trace[5], A), { frac: 0.5, hours: 15, shownTb: 54, overflowTb: 0 });
  assert.deepEqual(seedFill(trace[6], A), { frac: 1, hours: 30, shownTb: 108, overflowTb: 0 });
  assert.deepEqual(seedFill(trace[7], A), { frac: 1, hours: 30, shownTb: 108, overflowTb: 2.16 });
  assert.deepEqual(seedFill(trace[9], A), { frac: 1, hours: 30, shownTb: 108, overflowTb: 4.32 });
  assert.equal(hoursLabel(15), "15 h");
  assert.equal(hoursLabel(7.5), "7.5 h");
});

test("the gauge's hours are the clock since the policy was paired", () => {
  const paired = trace[4].elapsedMinutes;
  for (const i of [5, 6]) {
    assert.equal(seedFill(trace[i], A).hours * 60, trace[i].elapsedMinutes - paired);
  }
});

test("the ring holds the seed as 1.25 laps and the night as 2.5 % of one", () => {
  assert.deepEqual(ringArcs(A), {
    seedTurns: 1.25,
    slugFrac: 0.025,
    slugDegrees: 9,
    seedMinutes: 1800,
    slugMinutes: 36,
  });
  assert.equal(nightlyTb(A), 2.16);
  // The slug's minutes are the trace's own transfer at the incremental step,
  // and the night's terabytes are what that step added.
  assert.equal(trace[7].transferMinutes, ringArcs(A).slugMinutes);
  assert.equal(Number((trace[7].transferredTb - trace[6].transferredTb).toFixed(2)), nightlyTb(A));
  assert.deepEqual(trace.filter(ringShown).map((s: any) => s.step), [7, 8, 9]);
});

test("the gauge appears with the Azure namespace and the lock with the copy", () => {
  assert.deepEqual(trace.filter(gaugeShown).map((s: any) => s.step), [2, 3, 4, 5, 6, 7, 8, 9]);
  // targetWritable is false on every step; the lock waits for data to lock.
  assert.ok(trace.every((s: any) => s.targetWritable === false));
  assert.deepEqual(trace.filter(lockShown).map((s: any) => s.step), [5, 6, 7, 8, 9]);
});

test("on a failover the lock comes off while Azure takes writes", () => {
  for (const id of ["outage", "cluster-lost"]) {
    assert.deepEqual(failover[id].map(lockShown), [true, false, false, false, false, true, true], id);
    // The copy home fills the pipe the same way.
    assert.equal(pipeFill(failover[id][4], A).usedFrac, 0.8);
  }
});

test("a full lap is two half arcs and a quarter lap ends at three o'clock", () => {
  assert.equal(arcPath(10, 10, 2, 0, 0), "");
  assert.equal(arcPath(10, 10, 2, 0, 0.25), "M 10 8 A 2 2 0 0 1 12 10");
  assert.equal(arcPath(10, 10, 2, 0, 1), "M 10 8 A 2 2 0 1 1 10 12 A 2 2 0 1 1 10 8");
  // 9 degrees of a 3-unit ring is 0.47 units of arc.
  const [, x, y] = arcPath(0, 0, 3, 0, 0.025).match(/1 (\S+) (\S+)$/)!.map(Number);
  assert.ok(Math.abs(Math.hypot(x, y + 3) - 2 * 3 * Math.sin(Math.PI * 0.025)) < 1e-3);
});

test("the spoken summary names what is drawn at the step", () => {
  assert.equal(glyphSummary(trace[0], A), "The 10 Gb/s WAN link is idle.");
  assert.equal(
    glyphSummary(trace[5], A),
    "The WAN link carries 8 of 10 Gb/s; 2 Gb/s is left for everything else. First copy: 54 of 108 TB in Azure after 15 h. The Azure copy is read-only.",
  );
  assert.match(glyphSummary(trace[7], A), /nightly sync is 36 minutes \(2\.16 TB\) and the first copy was 1\.25 laps/);
});
