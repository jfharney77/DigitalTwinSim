// DCI-247: the helpers behind the chassis map, the bars and the planner.
// Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  MAX_RAW_TB,
  capacityBars,
  describeSlots,
  isIdle,
  ladderCells,
  planFor,
  rungFor,
  slotBoxes,
  slotText,
} from "../src/slots.ts";
import type { CapacityState, Rung, SlotFill } from "../src/types.ts";

// Dell's ladder, typed out: 12 TB steps and one of 16.
const TBS = [12, 24, 36, 48, 60, 72, 84, 96, 108, 120, 132, 144, 156, 168, 180, 192, 204, 216, 228, 240, 256];
const LADDER: Rung[] = TBS.map((tb, i) => {
  const enclosures = [96, 144, 192].filter((m) => tb > m).length;
  const full = tb > 24;
  return {
    tb,
    stepTb: tb - (TBS[i - 1] ?? 0),
    customerDrives: full ? 18 : 8,
    slotThree: full,
    enclosures,
    rawTb: (full ? 216 : 96) + 96 * enclosures,
    cacheGbPerTb: 0,
  };
});

const fill = (n: number, ssd: boolean): SlotFill[] => [
  "boot", "boot", "cache", ssd ? "cache" : "filler", "internal", "internal",
  ...Array(n).fill("customer"), ...Array(18 - n).fill("filler"),
];
const state = (over: Partial<CapacityState>): CapacityState => ({
  step: 0, phase: "fill", label: "", description: "", activeRegions: [], softwareUp: true,
  slots: fill(8, false), customerDrives: 8, slotThreeFilled: false, enclosures: 0, idleDrives: 0,
  rawTb: 96, allowedTb: 24, licensedTb: 24, storedTb: 24, cloudTierTb: 48, cacheTb: 1.92,
  cacheGbPerTb: 80, stepsBought: [], lastStepTb: 12, licensedAboveFittedTb: 0,
  capacityAboveCacheTb: 0, elapsedDays: 0, cycleCost: 1, ...over,
});

test("24 slots fit inside the row without overlap", () => {
  const boxes = slotBoxes(2, 17, 96, 15);
  assert.equal(boxes.length, 24);
  boxes.forEach((b, i) => {
    assert.ok(b.x >= 2 && b.x + b.w <= 98 && b.y >= 17 && b.y + b.h <= 32, `slot ${i}`);
    if (i > 0) assert.ok(boxes[i - 1].x + boxes[i - 1].w < b.x);
  });
});

test("each slot says what is in it", () => {
  assert.equal(slotText("cache", 2), "1.92 TB");
  assert.equal(slotText("cache", 3), "3.84 TB");
  assert.equal(slotText("filler", 3), "blank");
  assert.equal(slotText("customer", 9), "12 TB");
  assert.equal(slotText("boot", 0), "SSD");
});

test("ten drives fitted before the cache are idle, the first eight never are", () => {
  const s = state({ slots: fill(18, false), customerDrives: 18, idleDrives: 10 });
  const idle = s.slots.map((_, i) => i).filter((i) => isIdle(s, i));
  assert.deepEqual(idle, [14, 15, 16, 17, 18, 19, 20, 21, 22, 23]);
  assert.ok(!state({}).slots.some((_, i) => isIdle(state({}), i)));
});

test("the map reads out for a screen reader", () => {
  assert.equal(
    describeSlots(state({})),
    "13 of 24 slots hold a drive; 8 hold backups. Slot 3 is blank. 0 of 3 enclosures fitted.",
  );
  const s = state({ slots: fill(18, false), customerDrives: 18, idleDrives: 10 });
  assert.match(describeSlots(s), /10 of them add nothing yet/);
});

test("the bars share one scale, the largest build's raw terabytes", () => {
  const bars = capacityBars(state({ rawTb: 504, allowedTb: 256, licensedTb: 256, storedTb: 204 }));
  assert.deepEqual(bars.map((b) => b.id), ["fitted", "allowed", "licensed", "stored"]);
  assert.equal(bars[0].share, 1);
  assert.equal(bars[1].share, 256 / MAX_RAW_TB);
});

test("the 25th terabyte costs an SSD, ten drives and one step", () => {
  assert.deepEqual(planFor(24, LADDER)!.parts, []);
  const p = planFor(25, LADDER)!;
  assert.equal(p.rung.tb, 36);
  assert.deepEqual(p.parts, ["3.84 TB cache SSD in slot 3", "10 more 12 TB drives"]);
  assert.equal(p.steps, 3);
  assert.equal(p.unusedTb, 11);
});

test("past 240 the only licence is 256, and past 256 there is none", () => {
  assert.equal(rungFor(240, LADDER)!.tb, 240);
  assert.equal(rungFor(241, LADDER)!.tb, 256);
  assert.equal(planFor(241, LADDER)!.steps, 21);
  assert.ok(planFor(241, LADDER)!.parts.includes("3 enclosures of 12 x 8 TB"));
  assert.equal(planFor(257, LADDER), null);
});

test("the ladder cells tile the track and the last one is the widest", () => {
  const cells = ladderCells(LADDER, 512);
  assert.equal(cells[0].x, 0);
  for (let i = 1; i < cells.length; i += 1) {
    assert.ok(Math.abs(cells[i - 1].x + cells[i - 1].w - cells[i].x) < 1e-9);
  }
  const last = cells[cells.length - 1];
  assert.equal(last.x + last.w, 512);
  assert.equal(last.w, 32);
  assert.ok(cells.slice(0, -1).every((c) => c.w === 24));
  assert.deepEqual([...new Set(cells.map((c) => c.zone))], [0, 1, 2, 3, 4]);
});
