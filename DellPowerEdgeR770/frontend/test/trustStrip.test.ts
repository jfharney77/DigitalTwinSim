// DCI-256: the trust-gate strip's arithmetic. Run with `npm test`. The
// fixture is the served trace, kept current by backend/tests/test_trust_strip.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { minuteTicks, stripSummary, trustStrip, xAt } from "../src/trustStrip.ts";
import type { StripState } from "../src/trustStrip.ts";

const trace = JSON.parse(
  readFileSync(new URL("./fixtures/poweron.json", import.meta.url), "utf8"),
) as StripState[];
const d = trustStrip(trace);

test("the segments tile the whole clock", () => {
  assert.equal(d.segments[0].t0, 0);
  for (let i = 1; i < d.segments.length; i++)
    assert.equal(d.segments[i].t0, d.segments[i - 1].t1);
  assert.equal(d.segments[d.segments.length - 1].t1, 300);
  assert.equal(d.end, 300);
});

test("gate, inventory and first host watt come at the trace's times", () => {
  assert.deepEqual([d.gate, d.inventory, d.firstHost], [74, 86, 92]);
  assert.deepEqual([d.aloneSeconds, d.darkSeconds, d.moduleCount], [90, 18, 15]);
  assert.deepEqual([d.scmMax, d.mainMax], [20, 620]);
  assert.match(stripSummary(d), /alone for 90 s.*verified at 74 s.*first draws at 92 s/);
});

test("nothing but the DC-SCM draws before the first host watt", () => {
  for (const s of d.segments.filter((s) => s.t0 < d.firstHost))
    assert.equal(s.host + s.peripheral, 0);
});

test("the gate line is drawn strictly left of every host bar", () => {
  const bars = d.segments.filter((s) => s.host > 0);
  assert.ok(bars.length > 0);
  for (const s of bars) assert.ok(xAt(d.gate, d.end) < xAt(s.t0, d.end));
});

test("host watts at or before the gate throw", () => {
  const early = trace.map((s, i) => (i === 2 ? { ...s, hostWatts: 1 } : s));
  assert.throws(() => trustStrip(early), /not after the gate/);
  const same = trace.map((s, i) => (i === 3 ? { ...s, hostWatts: 1 } : s));
  assert.throws(() => trustStrip(same), /not after the gate/);
});

test("a reordered trace or a trace that never verifies throws", () => {
  const swapped = [...trace];
  [swapped[3], swapped[5]] = [swapped[5], swapped[3]];
  assert.throws(() => trustStrip(swapped), /clock does not advance/);
  assert.throws(
    () => trustStrip(trace.map((s) => ({ ...s, firmwareVerified: false }))),
    /verified firmware/,
  );
});

test("ticks are whole minutes inside the clock", () => {
  assert.deepEqual(minuteTicks(300), [0, 60, 120, 180, 240, 300]);
  assert.deepEqual(minuteTicks(100), [0, 60]);
});
