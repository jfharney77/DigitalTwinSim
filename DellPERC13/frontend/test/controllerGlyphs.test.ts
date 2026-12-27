// DCI-116: the arithmetic behind ControllerView's pack gauge, save stroke and
// write ledger. Run with `npm test` (node --test). The trace and the energy
// budget are saved from the engine and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  count,
  joules,
  ledgerSegments,
  maxAcknowledged,
  packGauge,
  parityNote,
  saveStroke,
} from "../src/controllerGlyphs.ts";
import type { EnergyBudget, WriteState } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/write.json", import.meta.url), "utf8"),
) as { trace: WriteState[]; energy: EnergyBudget };
const { trace, energy } = FX;
const MAX = maxAcknowledged(trace);
const WIDTH = 50;
const near = (a: number, b: number, eps = 1e-9) =>
  assert.ok(Math.abs(a - b) <= eps, `${a} is not within ${eps} of ${b}`);

test("the fixture is the trace the README tabulates", () => {
  assert.equal(trace.length, 14);
  assert.equal(MAX, 34816);
  assert.equal(energy.packNewJoules, 800);
});

test("on every step the four segments are end to end, from 0 to the acknowledged count", () => {
  for (const s of trace) {
    const segs = ledgerSegments(s, MAX, WIDTH);
    assert.deepEqual(segs.map((g) => g.key), ["drives", "cache", "flash", "lost"]);
    near(segs[0].x0, 0);
    for (let i = 1; i < segs.length; i++) near(segs[i].x0, segs[i - 1].x1);
    for (const g of segs) assert.ok(g.x1 >= g.x0, `step ${s.step}: ${g.key} runs backwards`);
    near(segs[3].x1, (WIDTH * s.writesAcknowledged) / MAX);
    assert.equal(
      segs.reduce((n, g) => n + g.count, 0),
      s.writesAcknowledged,
      `step ${s.step}: the buckets do not add up to the acknowledged count`,
    );
  }
});

test("step 2: more than a save, less than the line, and not armed", () => {
  const g = packGauge(trace[2], energy);
  near(g.fill, 364.8 / 800);
  near(g.arm, 384 / 800);
  near(g.saveLow, 307.2 / 800);
  assert.ok(g.fill > g.saveLow, "the pack holds more than one save costs");
  assert.ok(g.fill < g.arm, "and still less than the arming line");
  assert.equal(g.armed, false);
  assert.equal(g.spent, 0);
});

test("step 3: over the line and armed; the aged ceiling sits above the line", () => {
  const g = packGauge(trace[3], energy);
  assert.ok(g.fill > g.arm);
  assert.equal(g.armed, true);
  near(g.aged, 560 / 800);
  assert.ok(g.aged > g.arm, "an aged pack still clears the arming line");
});

test("steps 8 and 9: the save has spent 154 J and then 307.2 J, within 1 J", () => {
  near(packGauge(trace[8], energy).spent * 800, 154, 1);
  near(packGauge(trace[9], energy).spent * 800, 307.2, 1);
  // What the finished save spent is what the budget says one save costs.
  near(packGauge(trace[9], energy).spent, packGauge(trace[9], energy).saveLow, 1 / 800);
});

test("nothing is drawn as spent outside the save, an empty pack included", () => {
  for (const s of trace) {
    if (s.phase !== "save") assert.equal(packGauge(s, energy).spent, 0, `step ${s.step}`);
  }
  assert.equal(packGauge(trace[10], energy).fill, 0);
});

test("the bar is the same length from the cut to the dark; only the colours move", () => {
  const end = (i: number) => ledgerSegments(trace[i], MAX, WIDTH)[3].x1;
  near(end(7), end(9));
  for (const i of [7, 8, 9, 10]) near(end(i), WIDTH);
  const width = (i: number, k: number) => {
    const g = ledgerSegments(trace[i], MAX, WIDTH)[k];
    return g.x1 - g.x0;
  };
  // Between steps 8 and 9 the cache segment becomes the flash segment.
  near(width(8, 1), width(9, 2));
  assert.ok(width(8, 1) > 0);
  near(width(8, 2), 0);
  near(width(9, 1), 0);
  for (const s of trace) near(width(s.step, 3), 0); // lost is 0 on every step
});

test("the save stroke is half at step 8, whole at step 9, and stays through dark and restore", () => {
  near(saveStroke(trace[8]), 0.5);
  near(saveStroke(trace[9]), 1);
  for (const s of trace) {
    const want =
      s.phase === "save" ? s.savePercent / 100 : s.phase === "dark" || s.phase === "restore" ? 1 : 0;
    near(saveStroke(s), want);
  }
});

test("the failure phases: the image stays in flash on the dead card, and parity is noted", () => {
  // Frames the default trace never has, built from its dark frame.
  const at = (phase: WriteState["phase"]) => ({ ...trace[10], phase });
  near(saveStroke(at("deadcard")), 1);
  for (const p of ["replace", "import", "check"] as const) near(saveStroke(at(p)), 0);
  assert.equal(parityNote(at("import")), "parity may disagree");
  assert.equal(parityNote(at("check")), "parity agrees again");
  for (const s of trace) assert.equal(parityNote(s), null);
});

test("a zero scale or an empty budget draws nothing and does not divide by zero", () => {
  for (const g of ledgerSegments(trace[9], 0, WIDTH)) assert.deepEqual([g.x0, g.x1], [0, 0]);
  const g = packGauge(trace[9], { ...energy, packNewJoules: 0 });
  assert.deepEqual([g.fill, g.arm, g.saveLow, g.aged, g.spent], [0, 0, 0, 0, 0]);
});

test("labels: whole joules and grouped counts", () => {
  assert.equal(joules(364.8), "365 J");
  assert.equal(joules(307.2), "307 J");
  assert.equal(count(34816), "34,816");
  assert.equal(count(384), "384");
  assert.equal(count(0), "0");
});
