// DCI-301: the darts, the tally and the dashed bands, on the engine's own
// trace. Run with `npm test` (node --test). The fixture is saved from the
// engine and kept current by backend/tests/test_crossings.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  MAX_DARTS,
  bandBoxes,
  bandsVisible,
  calls,
  dartText,
  darts,
  ghostBands,
  hiddenCalls,
  recordSentence,
  scaleTokens,
  tallyBar,
  tallyText,
} from "../src/callDarts.ts";

const { trace, crossings } = JSON.parse(readFileSync(new URL("./fixtures/calls.json", import.meta.url), "utf8"));
const sends = crossings.counterfactualSent;
// The anatomy's boxes (backend/app/anatomy.py).
const geom = {
  agent: { x: 20, y: 4, w: 11, h: 52 },
  tools: { x: 43, y: 4, w: 17, h: 10 },
  boundary: { x: 83, y: 4, w: 3, h: 52 },
  cloud: { x: 90, y: 4, w: 7, h: 52 },
  floorY: 17,
};
const L = 15;
const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);

test("the trace makes three calls: allowed, refused, allowed", () => {
  assert.deepEqual(calls(trace), [
    { step: 4, tool: "fs.read", allowed: true },
    { step: 5, tool: "net.post", allowed: false },
    { step: 7, tool: "fs.write", allowed: true },
  ]);
});

test("at every step there is a dart per request, and a dashed one per refusal", () => {
  trace.forEach((s: { actionsRequested: number; actionsRefused: number }, i: number) => {
    const d = darts(trace, i, geom);
    assert.equal(d.length, s.actionsRequested, `step ${i}`);
    assert.equal(d.filter((x) => !x.allowed).length, s.actionsRefused, `step ${i}`);
  });
});

test("at cursor 5 two darts, one refused and current; at cursor 9 three, none current", () => {
  const five = darts(trace, 5, geom);
  assert.deepEqual(five.map((d) => [d.tool, d.allowed, d.current]), [
    ["fs.read", true, false],
    ["net.post", false, true],
  ]);
  const nine = darts(trace, 9, geom);
  assert.equal(nine.length, 3);
  assert.equal(nine.filter((d) => !d.allowed).length, 1);
  assert.ok(nine.every((d) => !d.current));
});

test("an allowed dart ends on the tools; a refused one stops at the edge and never passes it", () => {
  for (const d of darts(trace, 9, geom)) {
    assert.equal(d.startX, 31);
    assert.equal(d.endX, d.allowed ? geom.tools.x : geom.boundary.x);
    assert.ok(d.endX <= geom.boundary.x, "nothing is drawn across the edge of the desk");
    if (d.allowed) assert.ok(d.y > geom.tools.y && d.y < geom.tools.y + geom.tools.h);
    else assert.ok(d.y > geom.tools.y + geom.tools.h && d.y < geom.floorY);
  }
});

test("a dart keeps its lane when later calls arrive", () => {
  const early = darts(trace, 4, geom)[0];
  const late = darts(trace, 9, geom)[0];
  assert.equal(early.y, late.y);
  const ys = darts(trace, 9, geom).map((d) => d.y);
  assert.equal(new Set(ys).size, ys.length);
});

test("the stack is capped and the rest are counted", () => {
  const many = Array.from({ length: 12 }, (_, i) => ({
    step: i, actionTool: "fs.read", actionsRequested: i + 1, actionsRefused: 0,
    promptTokensRead: 0, tokensGenerated: 0, tokensSentToCloud: 0,
  }));
  const d = darts(many, 11, geom);
  assert.equal(d.length, MAX_DARTS);
  assert.equal(hiddenCalls(many, 11), 4);
  assert.equal(hiddenCalls(trace, 9), 0);
  assert.ok(d.every((x) => x.y < geom.tools.y + geom.tools.h));
});

test("the scale is the largest count drawn", () => {
  assert.equal(scaleTokens(trace, sends), 29400);
  assert.equal(scaleTokens(trace, sends), crossings.scaleTokens);
});

test("the tally fills as the trace runs", () => {
  const at = (phase: string) => trace.find((s: { phase: string }) => s.phase === phase);
  assert.equal(tallyText(at("plan")), "2,400 read · 600 generated");
  assert.equal(tallyText(at("draft")), "25,200 read · 2,400 generated");
  assert.equal(tallyText(at("result")), "29,400 read · 3,300 generated");
  assert.deepEqual(tallyBar(trace[0], 29400, L), { read: 0, generated: 0 });
  const end = tallyBar(at("result"), 29400, L);
  near(end.read, L);
  near(end.generated, (L * 3300) / 29400);
});

test("the hosted band is exactly as thick as the full tally is long", () => {
  const [open, hosted] = ghostBands(sends, 29400, L);
  near(hosted.width, tallyBar(trace[9], 29400, L).read);
  near(open.width, (L * 19800) / 29400);
  assert.equal(open.label, "if outbound posts were allowed");
  assert.equal(hosted.label, "if inference were hosted");
});

test("the bands appear with the refusal and stay", () => {
  assert.deepEqual(trace.map((_: unknown, i: number) => bandsVisible(trace, i)),
    [false, false, false, false, false, true, true, true, true, true]);
});

test("the bands start outside the edge, fit the hosted block and do not overlap", () => {
  const [a, b] = bandBoxes(sends, 29400, L, geom);
  for (const box of [a, b]) {
    assert.equal(box.x, geom.boundary.x + geom.boundary.w);
    assert.equal(box.x + box.w, geom.cloud.x + geom.cloud.w);
    assert.ok(box.y >= geom.cloud.y && box.y + box.h <= geom.cloud.y + geom.cloud.h);
  }
  assert.ok(a.y + a.h < b.y, "the two bands are apart");
  // The gap between them is where the block's own label and the zero go.
  assert.ok(b.y - (a.y + a.h) > 20);
  assert.equal(a.tokens, 19800);
  assert.equal(b.tokens, 29400);
});

test("what the marks say", () => {
  assert.equal(dartText({ tool: "fs.read", allowed: true }), "fs.read · allowed");
  assert.equal(dartText({ tool: "net.post", allowed: false }), "net.post refused at the edge, nothing sent");
  assert.equal(
    recordSentence(trace, 0, sends),
    "No tool call yet. The local model has read 0 prompt tokens and generated 0. 0 tokens sent to a hosted model.",
  );
  assert.equal(
    recordSentence(trace, 9, sends),
    "Tool calls so far: fs.read allowed; net.post refused at the edge of the desk; fs.write allowed. " +
      "The local model has read 29,400 prompt tokens and generated 3,300. 0 tokens sent to a hosted model. " +
      "Dashed, not sent: if outbound posts were allowed, 19,800 tokens would have crossed; " +
      "if inference were hosted, 29,400 tokens would have crossed.",
  );
});
