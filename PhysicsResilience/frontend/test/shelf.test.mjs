// DCI-056: the pure shelf and gate helpers the map draws from.
// Run: npm test (Node 22.6+ strips the TypeScript types).
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  COLLAPSED_TILE_W,
  MIN_SLOT_PITCH,
  describeGate,
  describeShelf,
  gateDrawn,
  gateOpen,
  isCollapsed,
  isSweep,
  ringFraction,
  shelfCaption,
  shelfCounts,
  shelfSlots,
  shelfSummary,
  sweepShelf,
} from "../src/shelf.ts";

const mark = (ageH, intact = true) => ({ ageH, intact });
// The map's two shelves: the backup block is 56 wide and the vault 28
// (backend/app/anatomy.py), each less 1.2 of padding a side.
const BACKUP = { x: 3.7, w: 53.6 };
const VAULT = { x: 71.7, w: 25.6 };

test("one slot per retention position, newest at the right, empties at the left", () => {
  const shelf = [mark(76), mark(52), mark(28), mark(4)];
  const slots = shelfSlots(shelf, 14, BACKUP);
  assert.equal(slots.length, 14);
  assert.deepEqual(slots.map((s) => s.state), [...Array(10).fill("empty"), ...Array(4).fill("intact")]);
  assert.deepEqual(slots.slice(10).map((s) => s.ageLabel), ["76 h old", "52 h old", "28 h old", "4 h old"]);
  assert.ok(slots.slice(0, 10).every((s) => s.ageLabel === ""));
  // Left to right, inside the box, not overlapping.
  for (let i = 1; i < slots.length; i++) assert.ok(slots[i].x >= slots[i - 1].x + slots[i - 1].w);
  assert.ok(slots[0].x >= BACKUP.x);
  assert.ok(slots[13].x + slots[13].w <= BACKUP.x + BACKUP.w + 1e-9);
  assert.ok(!isCollapsed(slots));
});

test("a full shelf after retention trimmed the oldest has no empty slot", () => {
  const shelf = Array.from({ length: 14 }, (_, i) => mark(24 * (13 - i), i < 10));
  const slots = shelfSlots(shelf, 14, VAULT);
  assert.equal(slots.length, 14);
  assert.deepEqual(slots.map((s) => s.state), [...Array(10).fill("intact"), ...Array(4).fill("corrupt")]);
  assert.equal(slots[13].ageLabel, "0 h old");
  assert.equal(slots[0].ageLabel, "312 h old");
});

test("an empty shelf is all dashed slots, and no retention is no slots", () => {
  assert.deepEqual(shelfSlots([], 3, VAULT).map((s) => s.state), ["empty", "empty", "empty"]);
  assert.deepEqual(shelfSlots([], 0, VAULT), []);
});

test("the cyberdetect preset's 30 slots still fit the narrowest shelf", () => {
  const slots = shelfSlots([mark(5)], 30, VAULT);
  assert.equal(slots.length, 30);
  assert.ok(VAULT.w / 30 >= MIN_SLOT_PITCH);
});

test("too narrow for the retention: one tile per state, with counts", () => {
  // 90 copies is the model's upper bound; the vault shelf is the narrowest.
  const shelf = [...Array.from({ length: 50 }, (_, i) => mark(400 - i * 4, false)),
                 ...Array.from({ length: 20 }, (_, i) => mark(80 - i * 4, true))];
  const slots = shelfSlots(shelf, 90, VAULT);
  assert.ok(isCollapsed(slots));
  assert.deepEqual(slots.map((s) => [s.state, s.count]), [["intact", 20], ["corrupt", 50], ["empty", 20]]);
  assert.equal(slots[0].ageLabel, "newest 4 h old");
  assert.equal(slots[1].ageLabel, "newest 204 h old");
  assert.equal(slots.reduce((a, s) => a + s.count, 0), 90);
  assert.ok(slots.every((s) => s.w === COLLAPSED_TILE_W));
  assert.ok(slots[2].x + slots[2].w <= VAULT.x + VAULT.w);
  // The wide shelf still draws all 66 it can.
  assert.equal(shelfSlots(shelf.slice(4), 66, BACKUP).length, 66);
  assert.ok(isCollapsed(shelfSlots(shelf, 90, BACKUP)));
});

test("summary, caption and the screen-reader sentence agree", () => {
  const shelf = [mark(127, true), mark(103, true), mark(79, true), mark(55, true), mark(31, false), mark(7, false)];
  assert.deepEqual(shelfSummary(shelf), { total: 6, intact: 4, corrupt: 2, newestCleanAgeH: 55, newestCleanIndex: 3 });
  assert.equal(shelfCaption(shelf, "no copies yet"), "newest clean copy: 55 h old");
  assert.equal(shelfCounts(shelf), "4 intact, 2 corrupt");
  assert.equal(describeShelf(shelf, 14), "6 copies: 4 intact, 2 corrupt; newest clean copy 55 hours old");
  const dead = shelf.map((c) => ({ ...c, intact: false }));
  assert.equal(shelfCaption(dead, "no copies yet"), "no clean copy left");
  assert.equal(describeShelf(dead, 14), "6 copies: 0 intact, 6 corrupt; no clean copy left");
  assert.equal(shelfCaption([], "no copies yet"), "no copies yet");
  assert.equal(describeShelf([], 14), "no copies held, 14 slots empty");
  assert.equal(describeShelf([mark(1)], 14), "1 copy: 1 intact, 0 corrupt; newest clean copy 1 hour old");
});

test("the gate: drawn only with a vault, open only in the sync hour", () => {
  assert.ok(!gateDrawn(-1));
  assert.ok(gateDrawn(0) && gateOpen(0));
  assert.ok(gateDrawn(5) && !gateOpen(5));
  assert.ok(!gateOpen(-1));
  assert.equal(describeGate(5), "closed, opens in 5 hours");
  assert.equal(describeGate(1), "closed, opens in 1 hour");
  assert.equal(describeGate(0), "open for this hour's vault sync");
  assert.equal(describeGate(-1), "no vault behind it, so it never opens");
  // A detector that has fired holds it shut through the sync hour.
  assert.ok(!gateOpen(0, true));
  assert.equal(describeGate(0, true), "closed, sync suspended after detection");
});

test("the ring is full just after a sync and empties to the next", () => {
  assert.equal(ringFraction(23, 24), 23 / 24);
  assert.equal(ringFraction(0, 24), 0);
  assert.equal(ringFraction(-1, 24), 0);
  assert.equal(ringFraction(30, 24), 1); // a config edit not yet simulated
  const seq = [23, 12, 5, 1, 0].map((h) => ringFraction(h, 24));
  for (let i = 1; i < seq.length; i++) assert.ok(seq[i] < seq[i - 1]);
});

test("the sweep is the one step where clean copies all go bad", () => {
  const before = [mark(71), mark(47), mark(23)];
  const after = [mark(72, false), mark(48, false), mark(24, false), mark(0, false)];
  assert.ok(isSweep(before, 239, after, 240));
  assert.ok(!isSweep(after, 240, after.map((c) => ({ ...c, ageH: c.ageH + 1 })), 241));
  assert.ok(!isSweep(before, 239, before.map((c) => ({ ...c, ageH: c.ageH + 1 })), 240));
  assert.ok(!isSweep(after, 240, before, 239), "scrubbing backwards is not a sweep");
  assert.ok(!isSweep(null, 0, after, 240));
  assert.ok(!isSweep(before, 239, [], 240));
});

test("the sweep turns the tiles newest first over three frames and ends on the trace", () => {
  const before = Array.from({ length: 9 }, (_, i) => mark(24 * (8 - i) + 23));
  const after = [...before.map((c) => mark(c.ageH + 1, false)), mark(0, false)];
  const intactAt = (step) => sweepShelf(before, 239, after, 240, step).map((c) => c.intact);
  // Frame 0: only the copy taken this tick (it never was clean) is hatched.
  assert.deepEqual(intactAt(0), [...Array(9).fill(true), false]);
  assert.deepEqual(intactAt(1), [...Array(6).fill(true), ...Array(4).fill(false)]);
  assert.deepEqual(intactAt(2), [...Array(3).fill(true), ...Array(7).fill(false)]);
  assert.deepEqual(sweepShelf(before, 239, after, 240, 3), after);
  // Ages are always the current tick's.
  assert.deepEqual(sweepShelf(before, 239, after, 240, 1).map((c) => c.ageH), after.map((c) => c.ageH));
});
