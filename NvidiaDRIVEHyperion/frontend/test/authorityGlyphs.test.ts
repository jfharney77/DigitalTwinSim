// DCI-171: the authority ledger on the map. The fixtures are kept equal to the
// engine by backend/tests/test_map_fixtures.py; the two SVG snapshots are the
// map as VehicleView drew it before the ledger existed.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { chapters, holdAt, holdStrip, shadowBar } from "../src/authorityGlyphs.ts";
import type { DriveState } from "../src/types.ts";
import { fixture, loadRenderer } from "./renderVehicleView.mjs";

const trace = fixture("trace") as DriveState[];
const double = fixture("double-fault") as DriveState[];
const anatomy = fixture("anatomy");
const render = await loadRenderer();
const snapshot = (name: string) =>
  readFileSync(new URL(`./fixtures/${name}.svg`, import.meta.url), "utf8").trimEnd();
const count = (svg: string, needle: string) => svg.split(needle).length - 1;
const sum = (values: number[]) => values.reduce((a, b) => a + b, 0);

test("one holder per step, and the chapters add up to the elapsed time", () => {
  assert.deepEqual(
    chapters(trace, 8).map((c) => c.holder),
    [null, "nobody", "nobody", "a", "a", "held", "b", "b", "b"],
  );
  for (const run of [trace, double])
    run.forEach((state, i) => assert.equal(sum(chapters(run, i).map((c) => c.ms)), state.elapsedMs));
  assert.equal(sum(chapters(trace, 8).map((c) => c.ms)), 742_120);
});

test("two columns growing on one step is refused", () => {
  const bad = [trace[2], { ...trace[3], authorityMsB: 1 }];
  assert.throws(() => chapters(bad, 1), /two ledger columns grew/);
});

test("the hold is 3.0 m at 120 ms and 5.0 m at 200 ms, as the engine says", () => {
  assert.equal(holdStrip(90, 120).metres, 3);
  assert.equal(holdStrip(90, 200).metres, 5);
  for (const run of [trace, double])
    run.forEach((state, i) => {
      const hold = holdAt(run, i);
      if (!hold) return assert.equal(state.handoverGapMs, 0);
      assert.ok(Math.abs(holdStrip(hold.speedKph, hold.holdMs).metres - state.handoverGapMetres) < 1e-9);
    });
  assert.equal(holdAt(double, 4)!.stopMetres, 78.125);
});

test("the shadow track is empty before the drive and full from the fault", () => {
  trace.forEach((_, i) => {
    const bar = shadowBar(trace, i);
    if (i < 3) assert.equal(bar.fraction, 0);
    if (i >= 5) assert.deepEqual(bar, { fraction: 1, ms: 660_120 });
  });
});

test("the double fault ends with the vehicle and 6,390 ms without a safe controller", () => {
  const all = chapters(double, double.length - 1);
  assert.deepEqual(all.map((c) => c.holder), ["nobody", "a", "held", "held", "vehicle", "vehicle"]);
  // The hold after the second fault and the vehicle's own stop.
  assert.equal(all[3].ms + all[4].ms, 6390);
  assert.equal(double.at(-1)!.secondsWithoutASafeController * 1000, 6390);
});

test("without a trace the SVG is byte-identical to the map before the ledger", () => {
  assert.equal(render({ anatomy }), snapshot("vehicle-bare"));
  assert.equal(
    render({
      anatomy,
      channelStates: ["faulted", "driving"],
      failed: new Set(["thor-a"]),
      active: new Set(["thor-b"]),
    }),
    snapshot("vehicle-channels"),
  );
});

test("at the fault the ribbon has one hatched chapter and the 3.0 m bracket", () => {
  const svg = render({ anatomy, ledger: { trace, cursor: 5 } });
  assert.equal(count(svg, 'data-holder="held"'), 1);
  assert.equal(count(svg, 'data-holder="b"'), 0);
  assert.equal(count(svg, 'class="hold-bracket"'), 1);
  assert.match(svg, /3\.0 m of road in 120 ms/);
  assert.match(svg, /viewBox="0 0 105 78"/);
  const later = render({ anatomy, ledger: { trace, cursor: 6 } });
  const order = [...later.matchAll(/data-holder="(\w+)"/g)].map((m) => m[1]);
  assert.deepEqual(order, ["nobody", "nobody", "a", "a", "held", "b"]);
  const last = render({ anatomy, ledger: { trace: double, cursor: 4 } });
  assert.match(last, /5\.0 m of road in 200 ms/);
  assert.match(last, /stops in 78\.1 m/);
});
