// DCI-395: the gap's open time as the counters and the map print it.
import { test } from "node:test";
import assert from "node:assert/strict";
import { fmtOpen, fmtTb, gapNote } from "../src/windowText.ts";

test("minutes under an hour, tenths of an hour above", () => {
  assert.equal(fmtOpen(0.33), "20 min"); // an ordinary day at 10 Gb/s
  assert.equal(fmtOpen(6.26), "6.3 h"); // the first copy
  assert.equal(fmtOpen(1), "1 h");
  assert.equal(fmtOpen(2.8), "2.8 h");
  assert.equal(fmtOpen(0.79), "47 min");
});

test("the gap says open with its time, or closed", () => {
  assert.equal(gapNote(true, 6.26), "open 6.3 h");
  assert.equal(gapNote(true), "open");
  assert.equal(gapNote(false, 6.26), "closed");
});

test("terabytes keep two decimals at most", () => {
  assert.equal(fmtTb(3.71), "3.71 TB");
  assert.equal(fmtTb(25), "25 TB");
});
