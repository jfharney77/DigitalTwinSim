// DCI-248. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  aboveText,
  buildHash,
  flowTop,
  leavesChart,
  linePath,
  parseHash,
  pumpText,
  settleText,
  ticks,
  windowFor,
  xAt,
  yAt,
  type Frame,
} from "../src/stepChart.ts";

const frame: Frame = { x: 40, y: 10, w: 400, h: 100, tMin: 0, tMax: 120, vMin: 0, vMax: 22 };
const STRATEGIES = ["hold", "pi-light", "pi-full", "feedforward", "full"];
const DELAYS = [0.1, 0.5, 1, 2, 5];

test("time and value map onto the frame's corners", () => {
  assert.equal(xAt(frame, 0), 40);
  assert.equal(xAt(frame, 120), 440);
  assert.equal(yAt(frame, 0), 110);
  assert.equal(yAt(frame, 22), 10);
  assert.equal(yAt(frame, 11), 60);
});

test("a value past the top is drawn on the top edge", () => {
  assert.equal(yAt(frame, 44), 10);
  assert.equal(yAt(frame, -3), 110);
});

test("the path keeps only samples inside the time window", () => {
  const samples = [0, 60, 120, 180].map((t) => ({ t, flowLpm: 90, riseK: 11 }));
  assert.equal(linePath(frame, samples, (s) => s.riseK), "M40.0 60.0 L240.0 60.0 L440.0 60.0");
  assert.equal(linePath(frame, [], (s) => s.riseK), "");
});

test("a curve that leaves the top stops there instead of running along it", () => {
  const samples = [10, 20, 30, 40].map((v, i) => ({ t: i * 60, flowLpm: 90, riseK: v }));
  const frame = { x: 0, y: 0, w: 180, h: 100, tMin: 0, tMax: 180, vMin: 0, vMax: 25 };
  assert.equal(linePath(frame, samples, (s) => s.riseK), "M0.0 60.0 L60.0 20.0 L120.0 0.0");
});

test("ticks are round and inside the range", () => {
  assert.deepEqual(ticks(0, 22), [0, 5, 10, 15, 20]);
  assert.deepEqual(ticks(8, 14, 3), [8, 10, 12, 14]);
  assert.deepEqual(ticks(0, 120, 4), [0, 50, 100]);
});

test("the small step is drawn whole and the big one for two minutes", () => {
  assert.equal(windowFor("full").tMax, 120);
  assert.equal(windowFor("light").tMax, 300);
  assert.ok(windowFor("full").rise[1] > 15);
  assert.ok(windowFor("light").rise[0] < 10 && windowFor("light").rise[1] > 10);
});

test("the flow axis clears the highest flow in the window", () => {
  const run = (f: number, t = 50) => ({ samples: [{ t, flowLpm: f, riseK: 10 }] });
  assert.equal(flowTop([run(395), run(431)], 120), 450);
  assert.equal(flowTop([run(200)], 120), 200);
  assert.equal(flowTop([run(90), run(431, 200)], 120), 100);
  assert.equal(flowTop([], 120), 50);
});

test("a held flow is reported as leaving the chart", () => {
  const held = [{ t: 50, flowLpm: 90, riseK: 30 }];
  assert.equal(leavesChart(held, 120, 22), true);
  assert.equal(leavesChart(held, 40, 22), false);
  assert.equal(leavesChart([{ t: 50, flowLpm: 90, riseK: 18.8 }], 120, 22), false);
});

test("summary wording", () => {
  assert.equal(settleText(null), "not settled");
  assert.equal(settleText(0), "never left");
  assert.equal(settleText(11.2), "11.2 s");
  assert.equal(aboveText(0), "never");
  assert.equal(aboveText(19.1), "19.1 s");
  assert.equal(pumpText(84.5), "1/84.5");
  assert.equal(pumpText(1), "all of it");
});

test("the hash round-trips and ignores what it does not know", () => {
  assert.deepEqual(parseHash("#loadstep", STRATEGIES, DELAYS), {
    strategy: null, caseId: null, delay: null,
  });
  assert.deepEqual(parseHash("#loadstep/pi-full&case=light", STRATEGIES, DELAYS), {
    strategy: "pi-full", caseId: "light", delay: null,
  });
  assert.deepEqual(parseHash("#loadstep/bang-bang&delay=3&case=huge", STRATEGIES, DELAYS), {
    strategy: null, caseId: null, delay: null,
  });
  const h = buildHash("feedforward", "full", 5, 1);
  assert.equal(h, "loadstep/feedforward&delay=5");
  assert.deepEqual(parseHash(`#${h}`, STRATEGIES, DELAYS), {
    strategy: "feedforward", caseId: null, delay: 5,
  });
  assert.equal(buildHash("hold", "full", 1, 1), "loadstep/hold");
});
