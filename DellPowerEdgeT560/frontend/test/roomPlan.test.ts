// DCI-120: the floor plan's geometry and the readout's words, checked without
// a DOM. Run with `npm test` (node --test). The answers are saved from the
// engine and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  DISTANCES,
  PLAN_H,
  PLAN_W,
  ROOM_X,
  ROOM_Y,
  SCALE,
  comparison,
  planGeom,
  readout,
  signed,
} from "../src/roomPlan.ts";
import type { ListenerResponse } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/listener.json", import.meta.url), "utf8"),
) as Record<string, ListenerResponse>;
const hard = FX["hard-1-1"];
const treated = FX["treated-3-2"];
const free = FX["free-2-1"];
const IDLE = 4;
const UNPLUGGED = 0;
const STANDBY = 1;

test("the chair sits at the chosen distance from the tower, to scale", () => {
  for (const fx of [hard, treated, free]) {
    const g = planGeom(fx.room, fx.listener.distanceM);
    assert.equal(g.chair.y, g.tower.y);
    assert.ok(Math.abs(g.chair.x - g.tower.x - fx.listener.distanceM * SCALE) < 1e-9);
  }
});

test("every chair the controls offer is inside the drawn room and the panel", () => {
  for (const d of DISTANCES) {
    const g = planGeom(hard.room, Number(d));
    assert.ok(g.room);
    assert.ok(g.chair.x - 2 > g.room.x, `${d} m`);
    assert.ok(g.chair.x + 2 < g.room.x + g.room.w, `${d} m`);
    assert.ok(g.chair.x + 2 < PLAN_W);
  }
});

test("ring labels stay inside the room", () => {
  const g = planGeom(hard.room, 1);
  assert.deepEqual(g.rings.map((r) => r.metres), [1, 2, 3, 4]);
  for (const ring of g.rings) {
    assert.equal(ring.r, ring.metres * SCALE);
    assert.ok(ring.lx > ROOM_X && ring.lx < ROOM_X + 5 * SCALE - 4);
    assert.ok(ring.ly > ROOM_Y && ring.ly < ROOM_Y + 4 * SCALE - 2);
    assert.ok(ring.ly < PLAN_H);
  }
});

test("the dashed circle is the engine's critical distance, and grows when the room is treated", () => {
  const h = planGeom(hard.room, 1);
  const t = planGeom(treated.room, 3);
  assert.equal(h.critical?.metres, 0.79);
  assert.equal(t.critical?.metres, 1.23);
  assert.ok(Math.abs(h.critical!.r - 0.79 * SCALE) < 1e-9);
  assert.ok(t.critical!.r > h.critical!.r);
  assert.equal(h.chairBeyondCritical, true);
  assert.equal(planGeom(hard.room, 0.5).chairBeyondCritical, false);
});

test("with no room there are no walls, no dashed circle and no tint", () => {
  const g = planGeom(free.room, 2);
  assert.equal(g.room, null);
  assert.equal(g.critical, null);
  assert.equal(g.chairBeyondCritical, null);
  assert.equal(g.roomTint, 0);
});

test("the hard room is tinted more strongly than the treated one", () => {
  assert.ok(planGeom(hard.room, 1).roomTint > planGeom(treated.room, 1).roomTint);
  assert.ok(planGeom(hard.room, 1).roomTint <= 0.2);
});

test("idle in the hard room at 1 m reads about 39 dB(A), most of it from the room", () => {
  const r = readout(hard.steps[IDLE], hard.room);
  assert.equal(r.hasFigure, true);
  assert.equal(r.total, "about 39 dB(A)");
  assert.equal(r.direct, "35 dB");
  assert.equal(r.room, "37 dB");
  assert.equal(r.dell, "35 dB(A)");
  assert.equal(r.power, "4.3 B");
  assert.match(r.verdict, /handed back by the room/);
});

test("with no room the readout says so and the level is the direct sound", () => {
  const r = readout(free.steps[IDLE], free.room);
  assert.equal(r.total, "about 29 dB(A)");
  assert.equal(r.direct, "29 dB");
  assert.equal(r.room, "none (no room)");
  assert.match(r.verdict, /no walls/);
});

test("a step with no Dell figure gets no invented level", () => {
  const off = readout(hard.steps[UNPLUGGED], hard.room);
  assert.equal(off.hasFigure, false);
  assert.equal(off.total, "fans stopped");
  const standby = readout(hard.steps[STANDBY], hard.room);
  assert.equal(standby.hasFigure, false);
  assert.equal(standby.total, "no Dell figure for this step");
  assert.equal(standby.power, "not published by Dell");
  assert.doesNotMatch(standby.total + standby.direct + standby.room, /\d/);
});

test("the comparison table prints the engine's levels for the step", () => {
  const rows = comparison(hard, hard.steps[IDLE]);
  assert.deepEqual(rows.map((r) => r.room.id), ["hard", "treated", "free"]);
  assert.deepEqual(rows[0].cells, ["39 dB(A)", "38 dB(A)", "37 dB(A)", "37 dB(A)"]);
  assert.deepEqual(rows[1].cells, ["37 dB(A)", "35 dB(A)", "34 dB(A)", "34 dB(A)"]);
  assert.equal(rows[2].cells[0], "35 dB(A)");
});

test("without a figure the table falls back to offsets from sound power", () => {
  const rows = comparison(hard, hard.steps[STANDBY]);
  assert.deepEqual(rows[0].cells, ["−4 dB", "−5 dB", "−6 dB", "−6 dB"]);
});

test("gaps are signed with a real minus", () => {
  assert.equal(signed(2), "+2");
  assert.equal(signed(-6), "−6");
  assert.equal(signed(-0.04), "0");
});
