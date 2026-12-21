import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  LABEL_PX,
  PLAN_PAD,
  PX_PER_M,
  countInside,
  dbToY,
  decayDb,
  decayLine,
  describePlan,
  drrDb,
  fmtDb,
  msToX,
  planSize,
  residualDb,
  seatsOnPlan,
} from "../src/roomPlan.ts";

// Written by the backend (GET /api/rooms and the trace's seat readings); the
// page's own arithmetic must agree with it to the rounding it was served at.
const fixture = JSON.parse(readFileSync(new URL("./rooms_fixture.json", import.meta.url), "utf8"));
const rooms = fixture.rooms.rooms;
const pickup = fixture.rooms.pickupRangeM;

test("every room's seats match the backend's readings", () => {
  assert.equal(rooms.length, 3);
  for (const room of rooms) {
    const seats = seatsOnPlan(room, { x: room.puckX, y: room.puckY }, room.seats, pickup);
    for (const [i, s] of seats.entries()) {
      const want = room.seats[i];
      assert.ok(Math.abs(s.distanceM - want.distanceM) < 0.0006, `${room.id} ${s.id} distance`);
      assert.ok(Math.abs(s.drrDb - want.drrDb) < 0.02, `${room.id} ${s.id}: ${s.drrDb} vs ${want.drrDb}`);
      assert.equal(s.inPickupRange, want.inPickupRange);
      assert.equal(s.insideCriticalDistance, want.insideCriticalDistance);
    }
    const c = countInside(seats);
    assert.equal(c.inRange, room.seatsInsidePickupRange);
    assert.equal(c.insideCritical, room.seatsInsideCriticalDistance);
  }
});

test("a moved puck is followed: the trace's own seat readings are reproduced", () => {
  const room = rooms.find((r: { id: string }) => r.id === fixture.rooms.defaultRoom);
  let moved = 0;
  for (const step of fixture.trace) {
    if (step.seats.length === 0) continue;
    const seats = seatsOnPlan(room, { x: step.puckX, y: step.puckY }, step.seats, pickup);
    for (const [i, s] of seats.entries()) {
      assert.ok(Math.abs(s.distanceM - step.seats[i].distanceM) < 0.0006);
      assert.ok(Math.abs(s.drrDb - step.seats[i].drrDb) < 0.02);
    }
    assert.equal(countInside(seats).insideCritical, step.seatsInsideCriticalDistance);
    assert.equal(countInside(seats).inRange, step.seatsInsidePickupRange);
    if (step.phase === "moved") {
      moved += 1;
      assert.ok(Math.abs(Math.max(...seats.map((s) => s.distanceM)) - 1.5) < 1e-9);
    }
  }
  assert.equal(moved, 1);
});

test("the ratio is zero at the critical distance and falls 6 dB per doubling", () => {
  assert.ok(Math.abs(drrDb(0.589, 0.589)) === 0);
  assert.ok(Math.abs(drrDb(1, 0.5) - drrDb(2, 0.5) - 20 * Math.log10(2)) < 1e-12);
});

test("the decay strip agrees with the backend's residual echo", () => {
  for (const room of rooms) {
    assert.ok(Math.abs(residualDb(room.t60S, fixture.rooms.aecTailMs) - room.residualEchoDb) < 0.006);
    assert.ok(Math.abs(residualDb(room.t60S, fixture.rooms.aecTailLongMs) - room.residualEchoLongDb) < 0.006);
    assert.ok(Math.abs(decayDb(room.t60S, room.t60S * 1000) + 60) < 1e-9);
    const line = decayLine(room.t60S, 400, 100);
    assert.ok(line.x2 <= 400 && line.y2 <= 100 && line.x2 > 0);
    // The line passes through the residual at the tail.
    const slope = line.y2 / line.x2;
    const yAtTail = slope * msToX(fixture.rooms.aecTailMs, 400);
    assert.ok(Math.abs(yAtTail - dbToY(room.residualEchoDb, 100)) < 0.02);
  }
});

test("every room is drawn at one scale and every seat and label stays inside it", () => {
  for (const room of rooms) {
    const size = planSize(room);
    assert.equal(size.width, room.lengthM * PX_PER_M + 2 * PLAN_PAD);
    const seats = seatsOnPlan(room, { x: room.puckX, y: room.puckY }, room.seats, pickup);
    for (const s of seats) {
      assert.ok(s.px > PLAN_PAD && s.px < size.width - PLAN_PAD, `${room.id} ${s.id}`);
      assert.ok(s.py > PLAN_PAD && s.py < size.height - PLAN_PAD, `${room.id} ${s.id}`);
      // The label must not cross the wall it points at, above or below.
      const edge = s.anchor === "start" ? s.labelX + LABEL_PX : s.labelX - LABEL_PX;
      assert.ok(edge > PLAN_PAD - 4 && edge < size.width - PLAN_PAD + 4, `${room.id} ${s.id} label at ${edge}`);
      assert.ok(s.labelY > PLAN_PAD + 12 && s.labelY < size.height - PLAN_PAD - 2, `${room.id} ${s.id} label y`);
    }
    // No two labels share a patch of the plan.
    const box = (s: (typeof seats)[number]) => ({
      x0: s.anchor === "start" ? s.labelX : s.labelX - LABEL_PX,
      x1: s.anchor === "start" ? s.labelX + LABEL_PX : s.labelX,
      y0: s.labelY - 11,
      y1: s.labelY + 3,
    });
    for (const [i, a] of seats.entries()) {
      for (const b of seats.slice(i + 1)) {
        const p = box(a);
        const q = box(b);
        const apart = p.x1 <= q.x0 || q.x1 <= p.x0 || p.y1 <= q.y0 || q.y1 <= p.y0;
        assert.ok(apart, `${room.id}: labels of ${a.id} and ${b.id} overlap`);
      }
      // Nor does a label run over another seat's dot.
      for (const b of seats) {
        if (b.id === a.id) continue;
        const p = box(a);
        const hit = b.px + 9 > p.x0 && b.px - 9 < p.x1 && b.py + 9 > p.y0 && b.py - 9 < p.y1;
        assert.ok(!hit, `${room.id}: label of ${a.id} covers seat ${b.id}`);
      }
    }
  }
});

test("decibels are written with a real minus sign and no negative zero", () => {
  assert.equal(fmtDb(-12.55), "\u221212.6 dB");
  assert.equal(fmtDb(2.87), "+2.9 dB");
  assert.equal(fmtDb(-0.01), "0.0 dB");
});

test("the description for a screen reader carries both counts and whose they are", () => {
  const room = rooms[1];
  const seats = seatsOnPlan(room, { x: room.puckX, y: room.puckY }, room.seats, pickup);
  const text = describePlan(room.name, room, seats, pickup);
  assert.match(text, /4 of 4 seats are inside it/);
  assert.match(text, /0 of 4 seats are inside it/);
  assert.match(text, /Dell's pickup range is 2.5 metres/);
  assert.match(text, /twin's estimate/);
});
