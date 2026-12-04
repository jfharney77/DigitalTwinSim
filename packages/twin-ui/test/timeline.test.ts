import { test } from "node:test";
import assert from "node:assert/strict";
import {
  MIN_SEGMENT_PERCENT,
  indexAtPercent,
  keyTarget,
  longestIndex,
  phaseOrder,
  scaleSentence,
  segmentSpan,
  segmentWidths,
} from "../src/components/timelineScale.ts";

const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);
const close = (a: number, b: number) => Math.abs(a - b) < 1e-9;

// A trace with a 240-second download in it, the case the scale exists for.
const COSTS = [1, 2, 240, 1, 6, 1, 3];

test("segment order and count equal the trace's", () => {
  for (const scale of ["sqrt", "linear"] as const) {
    const widths = segmentWidths(COSTS, scale);
    assert.equal(widths.length, COSTS.length);
    assert.ok(close(sum(widths), 100));
    // Order: a costlier step is never drawn narrower than a cheaper one.
    for (let i = 0; i < COSTS.length; i++)
      for (let j = 0; j < COSTS.length; j++)
        if (COSTS[i] > COSTS[j]) assert.ok(widths[i] >= widths[j], `${scale}: step ${i} vs ${j}`);
    // Each index maps back to itself: the segment at a step's centre is that step.
    widths.forEach((_, i) => assert.equal(indexAtPercent(widths, segmentSpan(widths, i).centre), i));
  }
});

test("no segment is narrower than the stated minimum", () => {
  for (const scale of ["sqrt", "linear"] as const) {
    for (const w of segmentWidths(COSTS, scale)) assert.ok(w >= MIN_SEGMENT_PERCENT - 1e-9);
  }
  // Linear without the floor would give the one-second steps 0.39%.
  assert.ok(close(segmentWidths(COSTS, "linear")[0], MIN_SEGMENT_PERCENT));
});

test("the square-root scale keeps the short steps readable", () => {
  const sqrt = segmentWidths(COSTS, "sqrt");
  const linear = segmentWidths(COSTS, "linear");
  assert.ok(sqrt[2] < linear[2]);
  assert.ok(sqrt[4] > linear[4]);
  // Above the floor, widths are in the ratio of the square roots.
  assert.ok(Math.abs(sqrt[2] / sqrt[4] - Math.sqrt(240 / 6)) < 1e-9);
});

test("more steps than the minimum leaves room for fall back to equal widths", () => {
  const many = segmentWidths(new Array(200).fill(1));
  assert.ok(close(sum(many), 100));
  assert.ok(many.every((w) => close(w, 0.5)));
  assert.deepEqual(segmentWidths([0, 0, 0]).map((w) => Math.round(w * 1000)), [33333, 33333, 33333]);
  assert.deepEqual(segmentWidths([]), []);
});

test("arrow keys move one step; Home and End jump to the ends", () => {
  assert.equal(keyTarget("ArrowRight", 3, 9), 4);
  assert.equal(keyTarget("ArrowLeft", 3, 9), 2);
  assert.equal(keyTarget("ArrowUp", 3, 9), 4);
  assert.equal(keyTarget("ArrowDown", 3, 9), 2);
  assert.equal(keyTarget("ArrowRight", 8, 9), 8);
  assert.equal(keyTarget("ArrowLeft", 0, 9), 0);
  assert.equal(keyTarget("Home", 5, 9), 0);
  assert.equal(keyTarget("End", 5, 9), 8);
  assert.equal(keyTarget("a", 5, 9), null);
  assert.equal(keyTarget("Tab", 5, 9), null);
});

test("the longest step is named only when one step is the longest", () => {
  assert.equal(longestIndex(COSTS), 2);
  assert.equal(longestIndex([1, 1, 1]), -1);
  assert.equal(longestIndex([3, 1, 3]), -1);
});

test("phases keep their first-appearance order, and the legend states the scale", () => {
  assert.deepEqual(phaseOrder(["a", "a", "b", "a", "c"]), ["a", "b", "c"]);
  assert.match(scaleSentence("sqrt"), /square root/);
  assert.match(scaleSentence("sqrt"), /1\.5%/);
  assert.match(scaleSentence("linear"), /proportional/);
});
