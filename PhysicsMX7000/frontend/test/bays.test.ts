import { test } from "node:test";
import assert from "node:assert/strict";
import { baysAt } from "../src/bays.ts";
import type { SimEvent, SledConfig } from "../src/types.ts";

const sled: SledConfig = { kind: "compute", cpuTdpW: 250, dimms: 16, drives: 2 };
const eight = Array.from({ length: 8 }, () => ({ ...sled }));
const events: SimEvent[] = [
  { atS: 300, action: "pull-sled", index: 3, value: 0 },
  { atS: 600, action: "pull-sled", index: 3, value: 1 },
  { atS: 700, action: "insert-sled", index: 3 },
];

test("a bay is filled, then open, then blanked, then filled again", () => {
  const at = (t: number) => baysAt(eight, events, t)[3];
  assert.deepEqual(at(299), { kind: "compute", open: false, pulled: false });
  assert.deepEqual(at(300), { kind: "empty", open: true, pulled: true });
  assert.deepEqual(at(600), { kind: "empty", open: false, pulled: true });
  assert.deepEqual(at(700), { kind: "compute", open: false, pulled: false });
});

test("an empty bay has its blank unless the build says otherwise", () => {
  const bays = baysAt(
    [{ ...sled, kind: "empty" }, { ...sled, kind: "empty", blank: false }],
    [{ atS: 0, action: "insert-sled", index: 0 }],
    10,
  );
  assert.equal(bays.length, 8);
  assert.deepEqual(bays.map((b) => b.open).slice(0, 3), [false, true, false]);
  assert.equal(bays[0].kind, "empty"); // nothing was pulled from it
});
