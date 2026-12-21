// DCI-141: the arithmetic behind KitView's clock bars and watt bucket. Run
// with `npm test` (node --test, the twin-ui setup). The mode table and the two
// traces are saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { SUM_TOLERANCE_W, clockBars, formatWatts, wattBucket } from "../src/kitGlyphs.ts";
import type { ClockRow } from "../src/kitGlyphs.ts";
import type { ModeState, PowerMode } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/kit.json", import.meta.url), "utf8"),
) as {
  modes: PowerMode[];
  healthy: ModeState[];
  modelDoesNotFit: ModeState[];
  fanStops: ModeState[];
};

const TRACES: [string, ModeState[]][] = [
  ["healthy", FX.healthy],
  ["model-does-not-fit", FX.modelDoesNotFit],
  ["fan-stops", FX.fanStops],
];

function row(rows: ClockRow[], regionId: string): ClockRow {
  const found = rows.find((r) => r.regionId === regionId);
  assert.ok(found, `no row for ${regionId}`);
  return found;
}

function bar(r: ClockRow, column: string) {
  const found = r.bars.find((b) => b.column === column);
  assert.ok(found, `no ${column} bar`);
  return found;
}

function at(phase: string): ModeState {
  const found = FX.healthy.find((s) => s.phase === phase);
  assert.ok(found, `no ${phase} step`);
  return found;
}

test("only the rows the map draws get bars, in table order", () => {
  const rows = clockBars(FX.modes, "25W");
  assert.deepEqual(rows.map((r) => r.regionId), ["mode-15w", "mode-25w", "mode-maxn"]);
  for (const r of rows) {
    assert.deepEqual(r.bars.map((b) => b.column), ["cpu", "gpu", "memory"]);
  }
});

test("the 25 W row's CPU bar is shorter than the 15 W row's; its GPU and memory bars are longer", () => {
  const rows = clockBars(FX.modes, "25W");
  const low = row(rows, "mode-15w");
  const high = row(rows, "mode-25w");
  assert.equal(bar(low, "cpu").mhz, 1497.6);
  assert.equal(bar(high, "cpu").mhz, 1344);
  assert.ok(bar(high, "cpu").fraction < bar(low, "cpu").fraction);
  assert.ok(bar(high, "gpu").fraction > bar(low, "gpu").fraction);
  assert.ok(bar(high, "memory").fraction > bar(low, "memory").fraction);
});

test("each bar is the row's cap over the largest cap in its column", () => {
  const rows = clockBars(FX.modes, null);
  const maxn = row(rows, "mode-maxn");
  // MAXN SUPER holds the largest figure in every column: 1,728, 1,020, 3,199.
  assert.deepEqual(maxn.bars.map((b) => b.mhz), [1728, 1020, 3199]);
  assert.deepEqual(maxn.bars.map((b) => b.fraction), [1, 1, 1]);
  assert.equal(bar(row(rows, "mode-25w"), "cpu").fraction, 1344 / 1728);
  assert.equal(bar(row(rows, "mode-15w"), "gpu").fraction, 612 / 1020);
  assert.equal(bar(row(rows, "mode-15w"), "memory").fraction, 2133 / 3199);
  // The 25 W row's memory cap is the table's largest, shared with MAXN SUPER.
  assert.equal(bar(row(rows, "mode-25w"), "memory").fraction, 1);
  for (const r of rows) {
    for (const b of r.bars) assert.ok(b.fraction > 0 && b.fraction <= 1);
  }
});

test("exactly the row in force is lit, and none when no row is in force", () => {
  for (const [name, regionId] of [["15W", "mode-15w"], ["25W", "mode-25w"], ["MAXN_SUPER", "mode-maxn"]]) {
    const lit = clockBars(FX.modes, name).filter((r) => r.lit);
    assert.deepEqual(lit.map((r) => r.regionId), [regionId]);
  }
  assert.equal(clockBars(FX.modes, null).filter((r) => r.lit).length, 0);
});

test("on every powered step the lit row is the row the map lights", () => {
  for (const [name, trace] of TRACES) {
    for (const s of trace.filter((x) => x.powered)) {
      const lit = clockBars(FX.modes, s.powerMode).filter((r) => r.lit);
      assert.equal(lit.length, 1, `${name} step ${s.step}`);
      assert.ok(s.activeRegions.includes(lit[0].regionId), `${name} step ${s.step}`);
      // The lit row's caps are the caps the step reports.
      assert.deepEqual(
        lit[0].bars.map((b) => b.mhz),
        [s.cpuMaxMhz, s.gpuMaxMhz, s.memoryMaxMhz],
        `${name} step ${s.step}`,
      );
    }
  }
});

test("MAXN SUPER has no budget and says so; the other rows carry theirs", () => {
  const rows = clockBars(FX.modes, "15W");
  assert.equal(row(rows, "mode-maxn").budgetWatts, null);
  assert.equal(row(rows, "mode-maxn").budgetLabel, "no budget");
  assert.equal(row(rows, "mode-15w").budgetLabel, "15 W");
  assert.equal(row(rows, "mode-25w").budgetLabel, "25 W");
});

test("the 25 W working step fills the bucket 3.5 / 14.0 / 3.5 / 3.0 with 1.0 W of headroom", () => {
  const s = at("high");
  assert.equal(s.step, 5);
  const b = wattBucket(s);
  assert.ok(b);
  assert.deepEqual(b.segments.map((x) => x.column), ["cpu", "gpu", "memory", "soc"]);
  assert.deepEqual(b.segments.map((x) => x.watts), [3.5, 14, 3.5, 3]);
  assert.deepEqual(b.segments.map((x) => x.from), [0, 3.5, 17.5, 21]);
  assert.equal(b.moduleWatts, 24);
  assert.equal(b.rim, 25);
  assert.equal(b.headroom, 1);
  assert.equal(b.over, 0);
});

test("the 15 W working step fills the bucket 3.0 / 7.5 / 2.0 / 2.0 under a lower rim", () => {
  const b = wattBucket(at("low"));
  assert.ok(b);
  assert.deepEqual(b.segments.map((x) => x.watts), [3, 7.5, 2, 2]);
  assert.equal(b.rim, 15);
  assert.equal(b.headroom, 0.5);
  // The GPU segment nearly doubles between the rows; the CPU's barely moves.
  const high = wattBucket(at("high"));
  assert.ok(high);
  assert.equal(high.segments[1].watts - b.segments[1].watts, 6.5);
  assert.equal(high.segments[0].watts - b.segments[0].watts, 0.5);
});

test("the off step has no bucket", () => {
  const off = at("off");
  assert.equal(off.powered, false);
  assert.equal(wattBucket(off), null);
});

test("on every powered step of every trace the segments sum to moduleWatts and stay under the rim", () => {
  let checked = 0;
  for (const [name, trace] of TRACES) {
    for (const s of trace) {
      const b = wattBucket(s);
      if (!s.powered) {
        assert.equal(b, null, `${name} step ${s.step}`);
        continue;
      }
      assert.ok(b, `${name} step ${s.step}`);
      const sum = b.segments.reduce((t, x) => t + x.watts, 0);
      assert.ok(Math.abs(sum - s.moduleWatts) <= 1e-9, `${name} step ${s.step}: ${sum}`);
      assert.equal(b.moduleWatts, s.moduleWatts);
      // Each segment starts where the one below it ends.
      let from = 0;
      for (const seg of b.segments) {
        assert.ok(Math.abs(seg.from - from) <= 1e-9);
        assert.ok(seg.watts >= 0);
        from += seg.watts;
      }
      assert.equal(b.rim, s.modeBudgetWatts);
      assert.ok(Math.abs(b.headroom - s.headroomWatts) <= 1e-9, `${name} step ${s.step}`);
      assert.ok(b.headroom >= 0, `${name} step ${s.step} spills`);
      assert.equal(b.over, s.wattsOverModeBudget);
      assert.equal(b.over, 0);
      checked += 1;
    }
  }
  assert.equal(checked, 18); // 7 powered healthy steps, 6 of model-does-not-fit and 5 of fan-stops
});

test("a step whose columns miss moduleWatts throws, and names the step", () => {
  const s = { ...at("high"), gpuWatts: 12 };
  assert.throws(() => wattBucket(s), /step 5: .*sum to 22\.00 W.*24\.00 W/);
  // Just inside the tolerance draws; just outside it does not.
  const good = at("high");
  assert.ok(wattBucket({ ...good, moduleWatts: good.moduleWatts + SUM_TOLERANCE_W - 0.01 }));
  assert.throws(() => wattBucket({ ...good, moduleWatts: good.moduleWatts + SUM_TOLERANCE_W + 0.01 }));
});

test("a budget is written the way its mode is named", () => {
  assert.equal(formatWatts(25), "25");
  assert.equal(formatWatts(15), "15");
  assert.equal(formatWatts(7.5), "7.5");
});
