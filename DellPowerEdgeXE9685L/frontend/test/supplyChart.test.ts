// DCI-383: the supply-water chart's geometry and sentences, on the figures
// backend/tests/test_supply.py pins.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  IH, IW, PAD, clockText, describe, lineLabels, linePath, offChart, plateSentence, supplyQuery, x, y,
} from "../src/supplyChart.ts";

const full = {
  inletC: 40, clock: 1, dieC: 78.28, gpuWatts: 1070.1, amplification: 1.308,
  blindDieC: 75.77, state: "full", limitedBy: "none",
};

test("the axes run 20 to 65 °C and half to full clock", () => {
  assert.equal(x(20), PAD.left);
  assert.equal(x(65), PAD.left + IW);
  assert.equal(y(1), PAD.top);
  assert.equal(y(0.5), PAD.top + IH);
});

test("a curve is one move and then lines, in the order given", () => {
  const d = linePath(
    [{ supplyC: 20, clock: 1, firstClock: 1 }, { supplyC: 65, clock: 0.5, firstClock: 1 }],
    (p) => p.clock,
  );
  assert.equal(d, `M ${PAD.left} ${PAD.top} L ${PAD.left + IW} ${PAD.top + IH}`);
});

// A label's text spans from textX in the direction it opens.
const span = (l: { textX: number; anchor: string; text: string }) =>
  l.anchor === "end" ? [l.textX - l.text.length * 6.6, l.textX] : [l.textX, l.textX + l.text.length * 6.6];

test("the two line labels sit on separate rows and open away from the edge", () => {
  const [limit, runaway] = lineLabels(47.0, 59.65);
  assert.equal(limit.text, "full clocks up to 47.0 °C");
  assert.equal(runaway.text, "no steady state at full clock above 59.6 °C");
  assert.notEqual(limit.row, runaway.row);
  assert.deepEqual([limit.kind, runaway.kind], ["limit", "runaway"]);
  assert.equal(limit.anchor, "end");
  assert.equal(runaway.anchor, "end");
});

test("no label lies across the other line, for every pair the panel can show", () => {
  // Only the upper row's line (row 0) passes through the lower row's text.
  let seen = 0;
  for (let limit = 10; limit <= 60; limit += 0.7) {
    for (let gap = 1; gap <= 45; gap += 0.9) {
      const labels = lineLabels(limit, limit + gap);
      if (labels.length < 2) continue;
      seen += 1;
      const upper = labels.find((l) => l.row === 0)!;
      const lower = labels.find((l) => l.row === 1)!;
      const [from, to] = span(lower);
      assert.ok(upper.x <= from || upper.x >= to, `limit ${limit} runaway ${limit + gap}`);
      for (const l of labels) {
        const [a, b] = span(l);
        assert.ok(a >= 0 && b <= 720, `${l.text} off the chart at ${limit}, ${limit + gap}`);
      }
    }
  }
  assert.ok(seen > 500);
});

test("a limit off the chart is not drawn and is said in words", () => {
  assert.equal(lineLabels(15.4, 90.3).length, 0);
  assert.deepEqual(lineLabels(15.4, 23.7).map((l) => [l.text, l.anchor]), [
    ["no steady state at full clock above 23.7 °C", "start"],
  ]);
  assert.equal(lineLabels(15.4, 23.7)[0].kind, "runaway");
  assert.equal(offChart("The full-clock limit", 15.41), "The full-clock limit is 15.4 °C, below the range drawn.");
  assert.equal(offChart("The runaway supply", 90.26), "The runaway supply is 90.3 °C, above the range drawn.");
  assert.equal(offChart("The full-clock limit", 47), null);
});

test("a clock reads as full or as a percentage", () => {
  assert.equal(clockText(1), "full clock");
  assert.equal(clockText(0.9622), "96.2 % clock");
});

test("a plate's sentence says what holds the clock", () => {
  assert.equal(
    plateSentence(full, "Each GPU"),
    "Each GPU: 40.0 °C at its plate, die 78.3 °C, 1,070 W, full clock. A model with no leakage would read 75.8 °C.",
  );
  const hot = { ...full, inletC: 50, clock: 0.9622, dieC: 88, gpuWatts: 1062.4, state: "throttled", limitedBy: "temperature" };
  assert.match(plateSentence(hot, "Second GPU"), /96\.2 % clock, held by the die limit\.$/);
  const capped = { ...hot, limitedBy: "power cap", gpuWatts: 1000 };
  assert.match(plateSentence(capped, "Each GPU"), /1,000 W, 96\.2 % clock, held by the 1,000 W cap\.$/);
  const gone = { ...full, dieC: null, gpuWatts: null, state: "runaway" };
  assert.match(plateSentence(gone, "Each GPU"), /no steady temperature/);
  const over = { ...hot, clock: 0.5, dieC: 91, state: "over-limit" };
  assert.match(plateSentence(over, "Each GPU"), /would shut down/);
});

test("the description carries both limits and the point shown", () => {
  const text = describe(40, [full], 47.0, 59.65);
  assert.match(text, /Full clocks hold up to 47\.0 °C/);
  assert.match(text, /Above 59\.6 °C/);
  assert.match(text, /At 40\.0 °C supply the GPU runs at full clock with its die at 78\.3 °C/);
});

test("the default view asks for nothing but the level", () => {
  assert.equal(supplyQuery(40, 1, "parallel", false), "");
  assert.equal(supplyQuery(50, 2, "series-low-flow", true), "&supply_c=50&foul=2&layout=series-low-flow&cap=1");
});
