// DCI-316: the split and scale behind the watts NodeView draws on the map.
// Run with `npm test` (node --test). The steps and the anatomy geometry are
// saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  RACK_POSITIONS,
  bankReadout,
  bankTags,
  gapCaption,
  ledgerCaption,
  ledgerStrip,
  markFraction,
  rackMarks,
} from "../src/nodeGlyphs.ts";
import type { GlyphStep } from "../src/nodeGlyphs.ts";

type Step = GlyphStep & { step: number; phase: string; nodesRacked: number };
const FX = JSON.parse(
  readFileSync(new URL("./fixtures/watts.json", import.meta.url), "utf8"),
) as { banks: string[]; coresPerNode: number; trace: Step[]; memoryFault: Step[] };
const T = FX.trace;
const at = (phase: string) => T.find((s) => s.phase === phase)!;
const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 5e-5, `${a} vs ${b}`);

test("full load: 8 W a bank beside 40 W as DIMMs, 250 GB/s each", () => {
  const tags = bankTags(at("load"), FX.banks);
  assert.deepEqual(tags.map((t) => t.id), FX.banks);
  for (const t of tags) {
    assert.equal(t.watts, 8);
    assert.equal(t.dimmWatts, 40);
    assert.equal(t.gbps, 250);
    assert.equal(t.barFraction, 0.2); // NVIDIA's one fifth, as a bar
    assert.equal(t.bandFraction, 0.5); // half the bank's height
  }
  assert.equal(tags.reduce((n, t) => n + t.watts, 0), at("load").memoryWatts);
  assert.equal(tags.reduce((n, t) => n + t.dimmWatts, 0), at("load").cfMemoryWatts);
});

test("idle (power-on): 2 W beside 10 W; the engine keeps the bandwidth figure", () => {
  const s = at("poweron");
  for (const t of bankTags(s, FX.banks)) {
    assert.equal(t.watts, 2);
    assert.equal(t.dimmWatts, 10);
    assert.equal(t.barFraction, 0.2);
    // The spec expected thinner bands at idle. The engine's idle step carries
    // the same 1,000 GB/s as full load, so the band is the same height.
    assert.equal(t.gbps, 250);
    assert.equal(t.bandFraction, at("load").memoryBandwidthGbps / 4 / 500);
  }
});

test("the ledger strip at full load: 468 / 32 / 100 with a 128 W overrun", () => {
  const strip = ledgerStrip(at("load"));
  assert.deepEqual(strip.segments.map((s) => [s.part, s.watts]), [
    ["cores", 468], ["memory", 32], ["rest", 100],
  ]);
  const [c, m, r] = strip.segments;
  near(c.to - c.from, 0.78);
  near(m.to - m.from, 0.0533);
  near(r.to - r.from, 0.1667);
  assert.equal(c.from, 0);
  assert.equal(r.to, 1);
  near(strip.dimmOverrun, 0.2133);
  assert.equal(strip.dimmOverrunWatts, 128);
  // Strip plus overrun is the DIMM node: 728 W.
  assert.equal(strip.nodeWatts + strip.dimmOverrunWatts, at("load").cfNodeWatts);
  assert.equal(
    ledgerCaption(strip),
    "cores 468 W · memory 32 W · rest 100 W · as DIMMs +128 W",
  );
});

test("the ledger strip at idle: 90 / 8 / 60 with a 32 W overrun", () => {
  const strip = ledgerStrip(at("poweron"));
  assert.deepEqual(strip.segments.map((s) => s.watts), [90, 8, 60]);
  assert.equal(strip.dimmOverrunWatts, 32);
  assert.equal(strip.nodeWatts + strip.dimmOverrunWatts, at("poweron").cfNodeWatts);
});

test("segments tile the strip on every step that draws one", () => {
  for (const s of [...T, ...FX.memoryFault]) {
    const strip = ledgerStrip(s);
    if (strip.segments.length === 0) continue;
    assert.equal(strip.segments[0].from, 0);
    for (let i = 1; i < strip.segments.length; i++) {
      assert.equal(strip.segments[i].from, strip.segments[i - 1].to);
    }
    assert.equal(strip.segments.at(-1)!.to, 1);
    assert.equal(
      strip.segments.reduce((n, g) => n + g.watts, 0),
      s.nodeWatts,
      `step ${s.step}`,
    );
  }
});

test("nothing extra is drawn while the node is absent, off, in standby, faulted or out", () => {
  for (const phase of ["empty", "seat", "standby", "fault", "swap"]) {
    const s = at(phase);
    for (const t of bankTags(s, FX.banks)) {
      assert.equal(t.watts, 0, phase);
      assert.equal(t.dimmWatts, 0, phase);
      assert.equal(t.gbps, 0, phase);
      assert.equal(t.barFraction, 0, phase);
      assert.equal(t.bandFraction, 0, phase);
      assert.equal(bankReadout(t), "0 W on this step");
    }
    const strip = ledgerStrip(s);
    assert.deepEqual(strip.segments, [], phase);
    assert.equal(strip.dimmOverrun, 0, phase);
    assert.equal(ledgerCaption(strip), "");
  }
});

test("rack marks: 33 and 27, six nodes and 864 cores, from the step the engine first states them", () => {
  // The engine's nodesWithinBudget is 0 until the node is at load (step 4),
  // so the marks appear there, not at the first racked node (step 1).
  for (const s of T) {
    const m = rackMarks(s);
    if (s.step < at("load").step) {
      assert.deepEqual(m, { fits: 0, withDimms: 0, gapNodes: 0, gapCores: 0 }, `step ${s.step}`);
      assert.equal(gapCaption(m), "");
    } else {
      assert.deepEqual(m, { fits: 33, withDimms: 27, gapNodes: 6, gapCores: 864 }, `step ${s.step}`);
    }
  }
  // The gap stays drawn through the fault and the swap: the budget does not change.
  assert.equal(rackMarks(at("fault")).gapNodes, 6);
  assert.equal(rackMarks(at("swap")).gapNodes, 6);
  assert.equal(gapCaption(rackMarks(at("load"))), "6 nodes, 864 cores the slots would cost");
});

test("the gap's cores are the engine's, and equal six nodes of 144", () => {
  const m = rackMarks(at("budget"));
  assert.equal(m.gapCores, m.gapNodes * FX.coresPerNode);
  assert.equal(at("budget").nodesWithinBudget * 600, 19_800);
  assert.equal(at("budget").cfNodesWithinBudget * at("budget").cfNodeWatts, 19_656);
});

test("the failure scenario's steps draw the same marks and never a negative figure", () => {
  for (const s of FX.memoryFault) {
    assert.deepEqual(rackMarks(s), { fits: 33, withDimms: 27, gapNodes: 6, gapCores: 864 });
    for (const t of bankTags(s, FX.banks)) {
      assert.ok(t.watts >= 0 && t.dimmWatts >= t.watts);
      assert.ok(t.bandFraction >= 0 && t.bandFraction <= 1);
    }
  }
});

test("mark positions are inside the strip and ordered", () => {
  assert.equal(RACK_POSITIONS, 42);
  const a = markFraction(27);
  const b = markFraction(33);
  assert.ok(0 < a && a < b && b < 1);
  near(b - a, 6 / 42);
  assert.equal(markFraction(99), 1);
  assert.equal(markFraction(-1), 0);
});

test("what a screen reader hears for a bank at load", () => {
  assert.equal(
    bankReadout(bankTags(at("load"), FX.banks)[0]),
    "8 W here, 40 W as DIMMs by the twin's yardstick, 250 GB/s",
  );
});

test("no banks, no tags", () => {
  assert.deepEqual(bankTags(at("load"), []), []);
});
