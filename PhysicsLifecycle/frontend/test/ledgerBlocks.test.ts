// DCI-091: the carbon ledger's entries and bar geometry, checked without a
// DOM. Run with `npm test` (node --test, the twin-ui setup). The traces are
// saved from the engine's two laptop presets over 2,920 days and kept current
// by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  FIXED_SCALE_KG,
  LEDGER_ROUNDING_KG,
  UNNAMED_PART,
  barLayout,
  blocksTotalKg,
  crisisPins,
  ledgerBlocks,
  ledgerCaption,
  ledgerScaleKg,
  partLetter,
  spreadLabels,
} from "../src/ledgerBlocks.ts";
import type { LedgerBlock, LedgerLog, StripState } from "../src/ledgerBlocks.ts";

interface SavedRun {
  columns: Record<string, (number | boolean)[]>;
  log: { tD: number; severity: string; message: string }[];
}
type Row = StripState & { usefulYears: number; carbonPerUsefulYear: number };

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/ledger.json", import.meta.url), "utf8"),
) as { serviceable: SavedRun; sealed: SavedRun };

function rows(run: SavedRun): Row[] {
  const names = Object.keys(run.columns);
  return run.columns.tD.map(
    (_, i) => Object.fromEntries(names.map((n) => [n, run.columns[n][i]])) as unknown as Row,
  );
}

const SERVICEABLE = rows(FX.serviceable);
const SEALED = rows(FX.sealed);
const LAST = 2920;
const shape = (blocks: LedgerBlock[]) =>
  blocks.map((b) =>
    b.kind === "use" ? ["use", b.kg] : b.kind === "part" ? ["part", b.day, b.kg, b.label] : ["device", b.day, b.kg, b.n],
  );

test("serviceable at day 2,920: one device, three parts, and the use block", () => {
  assert.equal(SERVICEABLE.length, LAST + 1);
  assert.deepEqual(shape(ledgerBlocks(SERVICEABLE, FX.serviceable.log, LAST)), [
    ["device", 0, 246.4, 1],
    ["part", 912, 6, "A port broke"],
    ["part", 1278, 12, "The battery wore out"],
    ["part", 1642, 8, "The RAM became insufficient"],
    ["use", 168.1],
  ]);
});

test("the serviceable ledger grows one row of the spec's table at a time", () => {
  const at = (day: number) => shape(ledgerBlocks(SERVICEABLE, FX.serviceable.log, day));
  assert.deepEqual(at(0), [["device", 0, 246.4, 1], ["use", 0.1]]);
  assert.deepEqual(at(911).length, 2);
  assert.deepEqual(at(912), [["device", 0, 246.4, 1], ["part", 912, 6, "A port broke"], ["use", 52.5]]);
  assert.deepEqual(at(1278).slice(2), [["part", 1278, 12, "The battery wore out"], ["use", 73.6]]);
  assert.deepEqual(at(1642).slice(3), [["part", 1642, 8, "The RAM became insufficient"], ["use", 94.5]]);
});

test("sealed at day 2,920: three devices of 280 kg and use that stopped at 84.1", () => {
  const blocks = ledgerBlocks(SEALED, FX.sealed.log, LAST);
  assert.deepEqual(shape(blocks), [
    ["device", 0, 280, 1],
    ["device", 912, 280, 2],
    ["device", 1278, 280, 3],
    ["use", 84.1],
  ]);
  assert.equal(blocksTotalKg(blocks), 924.1);
  assert.equal(SEALED[LAST].totalCarbonKg, 924.1);
  // Recycled at day 1,460: the use block has stopped growing.
  assert.deepEqual(shape(ledgerBlocks(SEALED, FX.sealed.log, 1460)).at(-1), ["use", 84.1]);
});

test("the blocks sum to the state's total on every step of both presets", () => {
  for (const [trace, log] of [
    [SERVICEABLE, FX.serviceable.log],
    [SEALED, FX.sealed.log],
  ] as const) {
    let worst = 0;
    for (let i = 0; i < trace.length; i++) {
      const sum = ledgerBlocks(trace, log, i).reduce((s, b) => s + b.kg, 0);
      worst = Math.max(worst, Math.abs(sum - trace[i].totalCarbonKg));
    }
    assert.ok(worst <= LEDGER_ROUNDING_KG + 1e-9, `off by ${worst} kg`);
  }
});

test("the caption is the state's own figures, not a recomputation", () => {
  assert.equal(
    ledgerCaption(SERVICEABLE[LAST]),
    "total 440.5 kg ÷ 8.0 useful years = 55.1 kg per useful-year",
  );
  assert.equal(
    ledgerCaption(SEALED[LAST]),
    "total 924.1 kg ÷ 4.0 useful years = 231.0 kg per useful-year",
  );
});

test("a part whose log line is missing is still a block, labelled 'part'", () => {
  const log = FX.serviceable.log.filter((e) => e.tD !== 1278);
  const blocks = ledgerBlocks(SERVICEABLE, log, LAST);
  assert.deepEqual(shape(blocks)[2], ["part", 1278, 12, UNNAMED_PART]);
  assert.equal(blocksTotalKg(blocks), 440.5);
  assert.equal(partLetter(UNNAMED_PART), "+");
  // No log at all: the devices are still devices, by the device count.
  assert.deepEqual(shape(ledgerBlocks(SEALED, [], LAST)).slice(0, 3), [
    ["device", 0, 280, 1], ["device", 912, 280, 2], ["device", 1278, 280, 3],
  ]);
});

const state = (tD: number, embodiedKgCum: number, devicesConsumed: number, useKgCum = tD): StripState => ({
  tD, embodiedKgCum, useKgCum, devicesConsumed,
  totalCarbonKg: Math.round((embodiedKgCum + useKgCum) * 10) / 10,
  deviceAlive: true, onSecondLife: false,
});
const line = (tD: number, message: string): LedgerLog => ({ tD, message });

test("two events on one day are split by that day's log lines", () => {
  const twoParts = ledgerBlocks(
    [state(0, 246.4, 1), state(1, 246.4, 1), state(2, 264.4, 1)],
    [
      line(2, "A port broke — replaceable part fitted (+6 kgCO2e); the device lives on"),
      line(2, "The battery wore out — replaceable part fitted (+12 kgCO2e); the device lives on"),
    ],
    2,
  );
  assert.deepEqual(shape(twoParts), [
    ["device", 0, 246.4, 1],
    ["part", 2, 6, "A port broke"],
    ["part", 2, 12, "The battery wore out"],
    ["use", 2],
  ]);
  // A part and a whole device on one day: the part line carries its kg, the
  // device takes the rest.
  const mixed = ledgerBlocks(
    [state(0, 280, 1), state(1, 568, 2)],
    [
      line(1, "The RAM became insufficient — replaceable part fitted (+8 kgCO2e); the device lives on"),
      line(1, "A port broke — sealed design: whole-device replacement (+280 kgCO2e embodied, again)"),
    ],
    1,
  );
  assert.deepEqual(shape(mixed), [
    ["device", 0, 280, 1],
    ["part", 1, 8, "The RAM became insufficient"],
    ["device", 1, 280, 2],
    ["use", 1],
  ]);
  assert.equal(blocksTotalKg(mixed), 569);
  // Lines that do not account for the rise are not trusted: one block.
  const unexplained = ledgerBlocks(
    [state(0, 246.4, 1), state(1, 276.4, 1)],
    [
      line(1, "A port broke — replaceable part fitted (+6 kgCO2e); the device lives on"),
      line(1, "The battery wore out — replaceable part fitted (+12 kgCO2e); the device lives on"),
    ],
    1,
  );
  assert.deepEqual(shape(unexplained), [["device", 0, 246.4, 1], ["part", 1, 30, UNNAMED_PART], ["use", 1]]);
});

test("a telecom run has no ledger", () => {
  assert.deepEqual(ledgerBlocks([state(0, 0, 0, 0), state(1, 0, 0, 0)], [], 1), []);
  assert.deepEqual(ledgerBlocks([], [], 0), []);
});

test("part letters", () => {
  assert.deepEqual(
    ["A port broke", "The battery wore out", "The RAM became insufficient"].map(partLetter),
    ["P", "B", "R"],
  );
});

test("one run is drawn on a fixed 1,000 kg axis; two runs share the larger total", () => {
  assert.equal(ledgerScaleKg([440.5]), FIXED_SCALE_KG);
  assert.equal(ledgerScaleKg([924.1]), 1000);
  assert.equal(ledgerScaleKg([440.5, 924.1]), 924.1);
});

test("on one scale the sealed bar is about 2.1 times the serviceable one", () => {
  const scale = ledgerScaleKg([SERVICEABLE[LAST].totalCarbonKg, SEALED[LAST].totalCarbonKg]);
  const a = barLayout(ledgerBlocks(SERVICEABLE, FX.serviceable.log, LAST), scale, 40);
  const b = barLayout(ledgerBlocks(SEALED, FX.sealed.log, LAST), scale, 40);
  assert.ok(Math.abs(b.length / a.length - 924.1 / 440.5) < 1e-9);
  assert.ok(Math.abs(b.length / a.length - 2.1) < 0.01);
  assert.ok(Math.abs(b.length - 40) < 1e-9 && !b.overflow && !a.overflow);
  // Segments sit end to end and their widths are the blocks' kg.
  let x = 0;
  for (const s of a.segments) {
    assert.ok(Math.abs(s.x - x) < 1e-9);
    assert.ok(Math.abs(s.w - (s.block.kg * 40) / scale) < 1e-9);
    x += s.w;
  }
  assert.equal(a.segments.length, 5);
});

test("a total past the end of the axis is clipped and flagged", () => {
  const blocks: LedgerBlock[] = [
    { kind: "device", day: 0, kg: 280, n: 1 },
    { kind: "device", day: 5, kg: 280, n: 2 },
    { kind: "device", day: 9, kg: 280, n: 3 },
    { kind: "device", day: 12, kg: 280, n: 4 },
    { kind: "use", kg: 150 },
  ];
  const bar = barLayout(blocks, FIXED_SCALE_KG, 50);
  assert.equal(bar.overflow, true);
  assert.equal(bar.length, 50);
  assert.ok(bar.segments.every((s) => s.x + s.w <= 50 + 1e-9));
  // The fourth device is cut at the axis end; the use block has no room left.
  assert.equal(bar.segments.length, 4);
  assert.ok(Math.abs(bar.segments[3].w - 8) < 1e-9);
  assert.equal(barLayout(blocks.slice(0, 3), FIXED_SCALE_KG, 50).overflow, false);
});

test("the crisis strip: every crisis with its outcome, and the hand-off day", () => {
  assert.deepEqual(
    crisisPins(SERVICEABLE, FX.serviceable.log).map((p) => [p.day, p.outcome]),
    [[912, "part"], [1278, "part"], [1460, "second-life"], [1642, "part"]],
  );
  assert.deepEqual(
    crisisPins(SEALED, FX.sealed.log).map((p) => [p.day, p.outcome]),
    [[912, "device"], [1278, "device"], [1460, "recycled"]],
  );
});

test("letters over neighbouring slivers are spread apart, in order", () => {
  assert.deepEqual(spreadLabels([13.2, 13.7, 14.2], 1.25), [13.2, 14.45, 15.7]);
  assert.deepEqual(spreadLabels([1, 5, 9], 1.25), [1, 5, 9]);
});
