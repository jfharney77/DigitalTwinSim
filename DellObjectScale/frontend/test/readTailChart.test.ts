// DCI-138: the read-tail panel's words and bars. Run with `npm test`. The
// grid is saved from the backend with the trace and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  bars,
  frameLine,
  headline,
  loads,
  msLine,
  optionLabel,
  planFor,
} from "../src/readTailChart.ts";
import type { ObjectState, ReadTailResponse } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/trace.json", import.meta.url), "utf8"),
) as { trace: ObjectState[]; readtail: ReadTailResponse };
const data = FX.readtail;

test("the trace's own plan is in the grid and matches the get-wide step", () => {
  const plan = planFor(data, data.traceLoad, "node")!;
  const step = FX.trace[FX.trace.length - 1];
  assert.equal(step.phase, "get-wide");
  assert.equal(plan.choice, step.read!.hedgeChoice);
  assert.equal(plan.plainP99, step.read!.readP99PlainTs);
  assert.equal(plan.p99, step.read!.readP99Ts);
});

test("every load and slowness setting has a plan", () => {
  for (const slow of ["none", "reads", "node"]) {
    for (const load of loads(data)) assert.ok(planFor(data, load, slow), `${slow} ${load}`);
  }
});

test("the chosen option has the longest-but-one bar at most and unstable ones none", () => {
  for (const plan of data.plans) {
    const bs = bars(plan);
    assert.equal(bs.filter((b) => b.chosen).length, 1);
    for (const b of bs) {
      assert.ok(b.share >= 0 && b.share <= 1);
      if (!b.stable) assert.equal(b.share, 0);
    }
    const chosen = bs.find((b) => b.chosen)!;
    assert.ok(bs.every((b) => !b.stable || b.share >= chosen.share - 1e-12));
  }
});

test("the words name the choice and the frame is read plainly", () => {
  const healthy90 = planFor(data, 0.9, "none")!;
  assert.match(headline(healthy90), /no hedge helps/);
  const trace = planFor(data, 0.5, "node")!;
  assert.match(headline(trace), /92\.1 T/);
  assert.match(msLine(data, trace), /disk .* ms \(T = 60 ms\)/);
  assert.match(frameLine(data), /touches 1 fragment.*13 reads/);
  assert.equal(optionLabel(trace.options[1]), "1 parity read at once");
});
