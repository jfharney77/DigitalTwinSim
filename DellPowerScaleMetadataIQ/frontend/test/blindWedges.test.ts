// DCI-370: the arithmetic behind IndexPathView's wedges, age clock and first
// build bars. Run with `npm test` (node --test). The fixture is saved from the
// engine and kept current by backend/tests/test_unseen.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  ageText,
  blindSummary,
  buildBars,
  dialArc,
  dialPoint,
  dialTurn,
  fleetUnseenK,
  fullWedgeK,
  oldestAge,
  showsFirstBuild,
  unseenK,
  wedges,
  youngestAge,
} from "../src/blindWedges.ts";
import type { WedgeCluster } from "../src/blindWedges.ts";

interface Step {
  step: number;
  phase: string;
  indexAgeMinutes: number | null;
  changesNotInIndexK: number;
  unseenByClusterK: Record<string, number>;
}
const { clusters, traces } = JSON.parse(
  readFileSync(new URL("./fixtures/unseen.json", import.meta.url), "utf8"),
) as { clusters: WedgeCluster[]; traces: Record<string, Step[]> };
const main = traces.main;
const byStep = (i: number) => wedges(clusters, main, main[i].indexAgeMinutes).map((w) => w.unseenK);

test("every wedge is the engine's split, and the split adds up to its counter", () => {
  for (const [name, trace] of Object.entries(traces)) {
    for (const s of trace) {
      const ws = wedges(clusters, trace, s.indexAgeMinutes);
      assert.deepEqual(
        Object.fromEntries(ws.map((w) => [w.clusterId, w.unseenK])),
        s.unseenByClusterK,
        `${name} step ${s.step}`,
      );
      assert.equal(fleetUnseenK(clusters, s.indexAgeMinutes), s.changesNotInIndexK);
      assert.equal(ws.reduce((a, w) => a + w.unseenK, 0), s.changesNotInIndexK);
    }
  }
});

test("the table: Amsterdam 5, Austin 8, Singapore 2 thousand a minute", () => {
  assert.deepEqual(byStep(4), [1550, 2480, 620]);
  assert.deepEqual(byStep(6), [20, 32, 8]);
  assert.deepEqual(byStep(7), [130, 208, 52]);
  assert.deepEqual(byStep(9), [140, 224, 56]);
  assert.deepEqual(byStep(10), [20, 32, 8]);
  assert.equal(unseenK(clusters[1], 28), 224);
});

test("no index, no wedge", () => {
  for (const i of [0, 1, 2, 3]) {
    assert.equal(main[i].indexAgeMinutes, null);
    const ws = wedges(clusters, main, null);
    assert.deepEqual(ws.map((w) => [w.unseenK, w.area, w.largest]), [[0, 0, false], [0, 0, false], [0, 0, false]]);
  }
});

test("the full wedge is the most one cluster ever holds, which is after the first build", () => {
  // Step 5: the second snapshot exists but has not crossed, so the index is 332 minutes old.
  assert.equal(oldestAge(main), 332);
  assert.equal(fullWedgeK(clusters, main), 2656);
  const ws = wedges(clusters, main, 332);
  assert.equal(ws[1].area, 1);
  assert.equal(ws[1].side, 1);
  for (const s of main) {
    for (const w of wedges(clusters, main, s.indexAgeMinutes)) {
      assert.ok(w.area >= 0 && w.area <= 1);
      assert.ok(Math.abs(w.side * w.side - w.area) < 1e-12);
    }
  }
});

test("area follows the count: Austin's wedge is 8/5 of Amsterdam's and 4 times Singapore's", () => {
  const [ams, aus, sgp] = wedges(clusters, main, 28);
  assert.ok(Math.abs(aus.area / ams.area - 8 / 5) < 1e-12);
  assert.ok(Math.abs(aus.area / sgp.area - 4) < 1e-12);
  assert.ok(Math.abs(aus.area - 224 / 2656) < 1e-12);
});

test("at the answer Austin holds most of what the index cannot see: 224 of 420", () => {
  const ws = wedges(clusters, main, main[9].indexAgeMinutes);
  assert.deepEqual(ws.map((w) => w.largest), [false, true, false]);
  assert.equal(ws[1].site, "Austin");
  assert.equal(ws[1].regionId, "fs-c2");
  assert.equal(fleetUnseenK(clusters, 28), 420);
  assert.ok(ws[1].unseenK * 2 > 420);
});

test("a tie has no largest", () => {
  const even = clusters.map((c) => ({ ...c, changesPerMinuteK: 3 }));
  assert.deepEqual(wedges(even, main, 28).map((w) => w.largest), [false, false, false]);
});

test("the first build: 140, 87 and 310 minutes, and Singapore sets the wait", () => {
  const bars = buildBars(clusters);
  assert.deepEqual(bars.map((b) => b.minutes), [140, 87, 310]);
  assert.deepEqual(bars.map((b) => b.slowest), [false, false, true]);
  assert.equal(bars[2].site, "Singapore");
  assert.equal(bars[2].share, 1);
  assert.ok(Math.abs(bars[0].share - 140 / 310) < 1e-12);
  assert.deepEqual(main.filter((s) => showsFirstBuild(s.phase)).map((s) => s.step), [3, 4]);
});

test("the age clock: one turn is an hour, and it never reads zero", () => {
  assert.equal(youngestAge(main), 4);
  assert.equal(dialTurn(null), 0);
  assert.equal(dialTurn(28), 28 / 60);
  assert.equal(dialTurn(310), 1);
  assert.equal(youngestAge(main.slice(0, 4)), null);
  const [x, y] = dialPoint(10, 10, 4, 0.25);
  assert.ok(Math.abs(x - 14) < 1e-9 && Math.abs(y - 10) < 1e-9);
  assert.equal(dialArc(10, 10, 4, 0), "");
  assert.match(dialArc(10, 10, 4, 0.25), /^M 10 6 A 4 4 0 0 1 14\.000 10\.000$/);
  assert.match(dialArc(10, 10, 4, 0.75), / 0 1 1 6\.000 10\.000$/);
  assert.equal(dialArc(10, 10, 4, 1).split(" A ").length, 3);
  assert.equal(ageText(null), "no index yet");
  assert.equal(ageText(28), "28 min old");
});

test("the caption says what is drawn", () => {
  assert.deepEqual(blindSummary(clusters, main, main[0]), [
    "There is no index at this step, so there is nothing for it to be behind.",
  ]);
  assert.deepEqual(blindSummary(clusters, main, main[9]), [
    "The index is 28 minutes old. Changes made since then that it cannot see: ams-prod 140 thousand, aus-media 224 thousand, sgp-archive 56 thousand, 420 thousand in all.",
    "aus-media holds most of what the index cannot see.",
    "The index is never younger than 4 minutes in this run.",
  ]);
  const built = blindSummary(clusters, main, main[4]);
  assert.equal(built.length, 4);
  assert.equal(
    built[3],
    "First build: ams-prod 140 minutes, aus-media 87 minutes, sgp-archive 310 minutes. The slowest, sgp-archive, sets the 310-minute wait.",
  );
  assert.match(blindSummary(clusters, main, main[3])[1], /^First build/);
});
