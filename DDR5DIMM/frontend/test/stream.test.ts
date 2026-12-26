// The lane arithmetic and the deep link (node --test). The fixture is what
// POST /api/module serves for 1,024 lines, 75% on A;
// backend/tests/test_frontend_fixture.py keeps it current.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { lanes, streamFromHash, streamHash, summary } from "../src/stream.ts";

const verdict = JSON.parse(readFileSync(new URL("./fixtures/verdict.json", import.meta.url), "utf8"));

test("the busier subchannel's bar reaches the end and the other is shorter in proportion", () => {
  const [a, b] = lanes(verdict);
  assert.equal(a.busy, 1);
  assert.ok(Math.abs(b.busy - 1 / 3) < 0.001);
  assert.equal(a.text, "768 lines, 2,194.3 ns");
});

test("the summary is delivered over peak", () => {
  assert.equal(summary(verdict), `${verdict.deliveredGbs} of 44.8 GB/s (67%)`);
});

test("a stream survives the hash round trip and junk is refused", () => {
  const r = { mts: 6400, lines: 4096, shareOnA: 100 };
  assert.deepEqual(streamFromHash(`#${streamHash(r)}`), r);
  assert.equal(streamFromHash("#stream=fast/1/2"), null);
  assert.equal(streamFromHash("#anatomy"), null);
});
