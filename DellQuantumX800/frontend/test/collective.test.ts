import assert from "node:assert/strict";
import { test } from "node:test";
import {
  barWidth,
  bytesLabel,
  gainLabel,
  names,
  slotsUsed,
  timeLabel,
} from "../src/collective.ts";

test("sizes read in binary units", () => {
  assert.equal(bytesLabel(16384), "16 KiB");
  assert.equal(bytesLabel(65536), "64 KiB");
  assert.equal(bytesLabel(64 * 1024 ** 2), "64 MiB");
  assert.equal(bytesLabel(1024 ** 3), "1 GiB");
  assert.equal(bytesLabel(79236826), "75.6 MiB");
  assert.equal(bytesLabel(512), "512 B");
});

test("times switch to milliseconds at one millisecond", () => {
  assert.equal(timeLabel(4), "4.0 µs");
  assert.equal(timeLabel(709.7), "709.7 µs");
  assert.equal(timeLabel(1290.8), "1.29 ms");
  assert.equal(timeLabel(51622.4), "51.62 ms");
});

test("gains keep one decimal below ten", () => {
  assert.equal(gainLabel(1.78), "1.8 times");
  assert.equal(gainLabel(2.04), "2.0 times");
  assert.equal(gainLabel(16.14), "16 times");
});

test("bars start at no gain and stop at the scale's end", () => {
  assert.equal(barWidth(1, 18, 340), 0);
  assert.equal(barWidth(18, 18, 340), 340);
  assert.equal(barWidth(40, 18, 340), 340);
  assert.equal(barWidth(2, 18, 340), 20);
  assert.equal(barWidth(0.5, 18, 340), 0);
});

test("slots count one tree per switch per chosen job", () => {
  const jobs = [
    { id: "A", footprint: ["leaf-1", "leaf-2", "spine"] },
    { id: "B", footprint: ["leaf-3", "spine"] },
    { id: "C", footprint: ["leaf-1"] },
  ];
  assert.deepEqual(slotsUsed(jobs, ["A", "B"]), {
    "leaf-1": 1, "leaf-2": 1, "leaf-3": 1, spine: 2,
  });
  assert.deepEqual(slotsUsed(jobs, []), {});
});

test("job lists read as a phrase", () => {
  assert.equal(names([]), "none");
  assert.equal(names(["A"]), "A");
  assert.equal(names(["B", "C"]), "B and C");
  assert.equal(names(["A", "B", "C"]), "A, B and C");
});
