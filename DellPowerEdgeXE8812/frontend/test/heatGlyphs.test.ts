// DCI-221: the arithmetic behind RackView's heat overlay. Run with `npm test`
// (node --test). The trace and map are saved from the engine and kept current
// by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  airChute,
  boardWatts,
  boardsPerRack,
  branchStroke,
  downBoards,
  fabricTicks,
  islandRings,
  maxRise,
  riseTint,
  standsFor,
} from "../src/heatGlyphs.ts";
import type { PowerOnState, RackRegion } from "../src/types.ts";

const { trace, regions } = JSON.parse(
  readFileSync(new URL("./fixtures/heat.json", import.meta.url), "utf8"),
) as { trace: PowerOnState[]; regions: RackRegion[] };
const BOARDS = boardsPerRack(trace);
const MAX_W = Math.max(...trace.map((s) => boardWatts(s, BOARDS)));
const STEPS = [3, 5, 6, 7, 9];

test("the branch widths follow the board's watts", () => {
  assert.equal(BOARDS, 36);
  assert.deepEqual(STEPS.map((i) => boardWatts(trace[i], BOARDS)), [80, 3980, 4180, 4480, 8330]);
  const strokes = STEPS.map((i) => branchStroke(boardWatts(trace[i], BOARDS), MAX_W));
  assert.deepEqual(strokes.map((s) => s.toFixed(2)), ["0.62", "1.92", "1.96", "2.01", "2.60"]);
  assert.equal(branchStroke(0, MAX_W), 0);
});

test("the tint runs to the trace's own largest rise", () => {
  assert.deepEqual(STEPS.map((i) => trace[i].coolantRiseC), [0.1, 4.8, 5, 5.4, 10]);
  assert.equal(maxRise(trace), 10);
  assert.equal(riseTint(0, 10), "#3f8fd8");
  assert.equal(riseTint(10, 10), "#e86a33");
  assert.equal(riseTint(99, 10), "#e86a33");
  assert.equal(new Set(STEPS.map((i) => riseTint(trace[i].coolantRiseC, 10))).size, 5);
});

test("four rings from step 6, badge times 9, and no ring holds two boards", () => {
  for (const s of trace) {
    assert.equal(islandRings(regions, s.domainsFused).length, s.step >= 6 ? 4 : 0, `step ${s.step}`);
  }
  assert.equal(standsFor(regions, BOARDS), "× 9");
  for (const ring of islandRings(regions, 36)) {
    const inside = regions.filter(
      (r) =>
        r.kind === "gpu" &&
        r.x + r.w / 2 > ring.x &&
        r.x + r.w / 2 < ring.x + ring.w &&
        r.y + r.h / 2 > ring.y &&
        r.y + r.h / 2 < ring.y + ring.h,
    );
    assert.equal(inside.length, 4);
    assert.ok(inside.every((r) => r.id.endsWith(`-${ring.board}`)));
  }
});

test("scale-out ticks from step 7", () => {
  for (const s of trace) {
    assert.equal(fabricTicks(regions, s.fabricUp).length, s.step >= 7 ? 4 : 0, `step ${s.step}`);
  }
});

test("the air chute never fills, on any of the ten steps", () => {
  assert.equal(trace.length, 10);
  for (const s of trace) assert.equal(airChute(s.airWatts, s.itWatts), 0);
});

test("with one board out the others still draw a full board each", () => {
  const out: PowerOnState = {
    ...trace[9],
    itWatts: 291_550,
    domainsFused: 35,
    failedRegions: ["gpu1-b3", "gpu2-b3", "cpu-b3", "sensor-b3"],
  };
  assert.deepEqual(downBoards(out), ["b3"]);
  assert.equal(boardWatts(out, BOARDS), 8330);
  assert.deepEqual(downBoards({ ...trace[9], failedRegions: ["sensor-b3"] }), []);
});
