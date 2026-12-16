// TI-132: the capacity bar's segments. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { missingText, segments, units } from "../src/capacityBar.ts";

// The backend's last row at 90% fill (backend/tests/test_second_node.py).
const END = { step: 10, data: 2.25, copies: 1.75, spare: 0, free: 0, lost: 2, missing: 0.5 };

test("the segments fill the whole pool", () => {
  const total = segments(END, 6).reduce((a, s) => a + s.percent, 0);
  assert.ok(Math.abs(total - 100) < 1e-9);
});

test("words", () => {
  assert.equal(units(1.75), "1.75");
  assert.equal(units(2), "2");
  assert.equal(missingText(END), "Second copies missing: 0.5 of a node's worth.");
  assert.equal(missingText({ ...END, missing: 0 }), "Every piece of data has its second copy.");
});
