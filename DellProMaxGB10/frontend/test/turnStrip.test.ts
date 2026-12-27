// DCI-266. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { barsShown, layStrip, memoryParts, share, stripRow, stripText } from "../src/turnStrip.ts";
import type { TokenStrip } from "../src/types.ts";

const near = (a: number, b: number, tol: number) =>
  assert.ok(Math.abs(a - b) <= tol, `${a} is not within ${tol} of ${b}`);

// The engine's values; backend/tests/test_turns.py pins them there.
const pair: TokenStrip = {
  modelGb: 141,
  readGbPerUnit: [6, 6],
  segments: [
    { who: "a", ms: 36.63 },
    { who: "cable", ms: 0.5006 },
    { who: "b", ms: 36.63 },
    { who: "cable", ms: 0.5006 },
  ],
  tokenMs: 74.2613,
  tokensPerSecond: 13.5,
};
const single: TokenStrip = {
  modelGb: 60,
  readGbPerUnit: [3],
  segments: [{ who: "a", ms: 18.315 }],
  tokenMs: 18.315,
  tokensPerSecond: 54.6,
};

test("segments tile the row with no gap", () => {
  const laid = layStrip(pair, 600 / pair.tokenMs);
  laid.slice(1).forEach((s, i) => near(s.x, laid[i].x + laid[i].w, 1e-9));
  near(laid[3].x + laid[3].w, 600, 0.01);
});

test("each unit idles half the token and the cable is about 1%", () => {
  near(1 - share(pair, "a"), 0.507, 0.0005);
  near(1 - share(pair, "b"), 0.507, 0.0005);
  near(share(pair, "cable"), 0.0135, 0.0001);
});

test("the one-box row is drawn on the pair's scale", () => {
  const scale = 600 / pair.tokenMs;
  near(layStrip(single, scale)[0].w / 600, 18.32 / 74.26, 0.0005);
});

test("the text equivalent says what the drawing shows", () => {
  assert.equal(
    stripText(pair),
    "unit 1 36.6 ms, cable 0.5 ms, unit 2 36.6 ms, cable 0.5 ms; each unit idle 51% of the token; 13.5 tokens/s",
  );
  assert.ok(!stripText(single).includes("idle"));
});

test("memory halves leave 49 and 50 GB", () => {
  assert.deepEqual(memoryParts(71, 128, 8), { weights: 71, free: 49, reserve: 8 });
  assert.equal(memoryParts(70, 128, 8).free, 50);
});

test("each drawing appears only on its own steps", () => {
  assert.equal(stripRow("single"), "single");
  assert.equal(stripRow("steady"), "pair");
  assert.equal(stripRow("prefill"), null);
  assert.ok(barsShown("refused") && !barsShown("decode"));
});
