// DCI-289: the lab's preview sum and hash parsing. The backend grades; these
// numbers are pinned in backend/tests/test_labs.py too (51.67 and 43.33 ms).
import { test } from "node:test";
import assert from "node:assert/strict";
import { parseLabHash, previewMs } from "../src/labHelpers.ts";

const start = {
  distanceKm: 1200,
  fps: 30,
  inputMs: 1,
  renderMs: 3,
  encodeMs: 5,
  decodeMs: 3,
  jitterMs: 5,
  routeFactor: 1.5,
};

const near = (a: number | null, b: number) => assert.ok(a !== null && Math.abs(a - b) < 0.01, `${a} vs ${b}`);

test("the lab's start is 51.67 ms and 60 fps brings it to 43.33", () => {
  near(previewMs(start), 51.67);
  near(previewMs({ ...start, fps: 60 }), 43.33);
});

test("moving 556 km closer buys what 30 to 60 fps buys", () => {
  const closer = previewMs({ ...start, distanceKm: 1200 - 555.56 });
  near(closer, previewMs({ ...start, fps: 60 }) as number);
});

test("a host that sends nothing is never shown", () => {
  assert.equal(previewMs({ ...start, fps: 0 }), null);
});

test("lab hashes", () => {
  assert.deepEqual(parseLabHash("#labs"), { open: true, id: null });
  assert.deepEqual(parseLabHash("#lab=distance-or-frame-rate"), { open: true, id: "distance-or-frame-rate" });
  assert.deepEqual(parseLabHash("#reach"), { open: false, id: null });
  assert.deepEqual(parseLabHash(""), { open: false, id: null });
});
