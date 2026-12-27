import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { executionTitle, layoutStrip } from "../src/executions.ts";

const { batches, singleBatches } = JSON.parse(
  readFileSync(new URL("./executions.json", import.meta.url), "utf8"),
);
const s = layoutStrip(batches, singleBatches, 100, 6, 2, 8);
const lane = (l: string) => s.blocks.filter((b) => b.lane === l);
const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9, `${a} != ${b}`);

test("19 and 68 blocks whose widths add to the GPU busy time", () => {
  assert.equal(lane("dynamic").length, 19);
  assert.equal(lane("single").length, 68);
  assert.equal(s.endUs, 340000);
  const ms = (l: string) => (lane(l).reduce((t, b) => t + b.w, 0) / 100) * 340;
  near(ms("dynamic"), 72);
  near(ms("single"), 170);
});

test("the stream's size-4 blocks start at 109 ms and the burst fills two", () => {
  const six = batches.find((b: { id: number }) => b.id === 6);
  assert.deepEqual([six.dispatchUs, six.size], [109000, 4]);
  assert.equal(batches.filter((b: { size: number }) => b.size === 4).length, 10);
  const full = batches.filter((b: { size: number }) => b.size === 8);
  assert.deepEqual(full.map((b: { dispatchUs: number }) => b.dispatchUs), [300000, 306000]);
  assert.ok(full.every((b: { reason: string }) => b.reason === "full"));
});

test("batching off waits up to 70.5 ms and lines stay inside the lane", () => {
  const b = lane("single").find((b) => b.id === 51)!;
  assert.equal(b.record.dispatchUs, 217500);
  near(b.x - b.tailX, (70500 / 340000) * 100);
  assert.ok(s.blocks.every((b) => b.h + b.tailRise <= 8 && b.tailX >= 0));
});

test("cursor, titles and an empty run", () => {
  near(s.cursorX(170000), 50);
  assert.equal(s.cursorX(1e9), 100);
  assert.match(executionTitle("dynamic", batches.find((b: { id: number }) => b.id === 6)), /4 requests, dispatched at 109\.0 ms, ran 4\.0 ms/);
  assert.equal(layoutStrip([], [], 100, 6, 2, 8).blocks.length, 0);
});
