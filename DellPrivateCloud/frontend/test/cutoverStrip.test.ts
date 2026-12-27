// DCI-329: the cutover strip's layout, on the planner's own default answer
// (test/fixtures/cutover.json, kept equal to GET /api/cutover by
// backend/tests/test_cutover.py). Run with `npm test` (node --test).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { STRIP, bands, blocks, describe, fmtMin, fmtSeconds, overlaps, stripHeight } from "../src/cutoverStrip.ts";
import type { CutoverResponse } from "../src/types.ts";

const data: CutoverResponse = JSON.parse(
  readFileSync(new URL("./fixtures/cutover.json", import.meta.url), "utf8"),
);
const plan = data.plan;

test("one block per machine, inside the strip, none overlapping on a lane", () => {
  const all = blocks(plan);
  assert.equal(all.length, 40);
  for (const b of all) {
    assert.ok(b.x >= STRIP.left && b.x + b.w <= STRIP.width - STRIP.right + 0.001, b.slot.vm);
    assert.ok(b.y >= STRIP.top && b.y + b.h <= stripHeight(plan) - STRIP.axis, b.slot.vm);
    assert.ok(b.w > 20, b.slot.vm);
  }
  for (let i = 0; i < all.length; i++)
    for (let j = i + 1; j < all.length; j++)
      assert.ok(!overlaps(all[i], all[j]), `${all[i].slot.vm} over ${all[j].slot.vm}`);
});

test("a block is as wide as its minutes, and every label fits its block", () => {
  const all = blocks(plan);
  const byVm = new Map(all.map((b) => [b.slot.vm, b]));
  const lb = byVm.get("lb-1")!;
  const dns = byVm.get("dns-1")!;
  assert.ok(Math.abs((lb.w + 2) / (dns.w + 2) - 25 / 6) < 1e-9);
  assert.equal(all.filter((b) => b.label === "").length, 0);
});

test("the three single machines are the hatched ones", () => {
  assert.deepEqual(
    blocks(plan).filter((b) => b.single).map((b) => b.slot.vm).sort(),
    ["bat-1", "lb-1", "lic-1"],
  );
});

test("the bands are the waves, edge to edge", () => {
  const bs = bands(plan);
  assert.deepEqual(bs.map((b) => b.title), [
    "Wave 1: 17 machines, 44 min",
    "Wave 2: 17 machines, 40 min",
    "Wave 3: 6 machines, 25 min",
  ]);
  assert.ok(Math.abs(bs[0].x - STRIP.left) < 1e-9);
  assert.ok(Math.abs(bs[2].x + bs[2].w - (STRIP.width - STRIP.right)) < 1e-9);
  for (let i = 1; i < bs.length; i++)
    assert.ok(Math.abs(bs[i - 1].x + bs[i - 1].w - bs[i].x) < 1e-9);
});

test("no wave draws two instances of one service", () => {
  const seen = new Set<string>();
  for (const s of plan.slots) {
    const key = `${s.code}/${s.wave}`;
    assert.ok(!seen.has(key), key);
    seen.add(key);
  }
});

test("times read plainly", () => {
  assert.equal(fmtSeconds(0), "0 s");
  assert.equal(fmtSeconds(2580), "43 min");
  assert.equal(fmtSeconds(3720), "1 h 2 min");
  assert.equal(fmtMin(39.75), "39.8 min");
  assert.equal(fmtMin(44), "44 min");
});

test("the description carries the numbers the drawing shows", () => {
  const d = describe(plan, data.serviceDowntimeSeconds, data.plannedRestartSeconds);
  for (const part of ["4 lanes", "109 min", "wave 1 has 17 machines", "Service downtime 0 s", "43 min"])
    assert.ok(d.includes(part), part);
});
