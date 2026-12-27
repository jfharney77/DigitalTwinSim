// DCI-031: the arithmetic behind FactoryView's gauges, rack grid and label
// plates. Run with `npm test` (node --test, the twin-ui setup). The traces
// are saved from the engine and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  LABEL_COLOR,
  LIMITING,
  STAT_COLOR,
  STOPS,
  contrastOnFill,
  contrastOnPlate,
  couplings,
  gaugeRects,
  rackCells,
  rackSentence,
  rackSplit,
  statusColor,
  textWidth,
} from "../src/components/factoryCouplings.ts";
import type { Bar, Coupling } from "../src/components/factoryCouplings.ts";
import type { SimState } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/traces.json", import.meta.url), "utf8"),
) as {
  racks: number;
  gpusPerRack: number;
  default: SimState[];
  fedHour: SimState;
  starvedHour: SimState;
  cappedHour: SimState;
  failedHour: SimState;
  failedRacks: number;
  failedGpusPerRack: number;
};

const BAR: Bar = { x: 10, y: 5, length: 10, thickness: 1.5, from: "left" };
const byId = (s: SimState, level = 3) =>
  Object.fromEntries(couplings(s, level).map((c) => [c.id, c])) as Record<string, Coupling>;
const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const close = (a: number, b: number, what: string) =>
  assert.ok(Math.abs(a - b) < 1e-9, `${what}: ${a} vs ${b}`);

test("on every hour of the default trace the helper's values are the trace fields", () => {
  assert.equal(FX.default.length, 481);
  for (const s of FX.default) {
    const c = byId(s);
    assert.deepEqual(Object.keys(c), ["data", "fabric", "power", "cooling"]);

    assert.equal(c.data.track, s.storageDemandGbps);
    assert.equal(c.data.fill, s.storageSupplyGbps);
    close(c.data.f, s.storageDemandGbps > 0 ? clamp01(s.storageSupplyGbps / s.storageDemandGbps) : 0, `data f at ${s.tH}`);

    assert.equal(c.fabric.track, 100);
    assert.equal(c.fabric.fill, s.fabricEffPct);
    close(c.fabric.f, s.phase === "train" ? s.fabricEffPct / 100 : 0, `fabric f at ${s.tH}`);

    assert.equal(c.power.track, s.mwBudget);
    assert.equal(c.power.fill, s.facilityMw);
    close(c.power.f, s.facilityMw > 0 ? clamp01(s.facilityMw / s.mwBudget) : 0, `power f at ${s.tH}`);
    assert.equal(c.power.atWall, s.powerCapped);

    assert.equal(c.cooling.track, s.facilityMw);
    close(c.cooling.fill, s.facilityMw / s.pue, `cooling fill at ${s.tH}`);
    close(c.cooling.f, s.facilityMw > 0 ? 1 / s.pue : 0, `cooling f at ${s.tH}`);

    for (const g of Object.values(c)) {
      assert.ok(g.f >= 0 && g.f <= 1);
      close(g.short, g.active ? 1 - g.f : 0, `${g.id} short at ${s.tH}`);
      assert.ok(g.label.length > 0 && g.aria.length > 0);
    }
  }
});

test("the drawn fill fraction is the helper's f, from either end, on every hour", () => {
  for (const s of FX.default) {
    for (const c of couplings(s, 3)) {
      for (const from of ["left", "right"] as const) {
        const g = gaugeRects(c, { ...BAR, from });
        close(g.fill.width / g.track.width, c.f, `${c.id} fill at ${s.tH}`);
        close(g.fill.width + g.rest.width, BAR.length, `${c.id} parts at ${s.tH}`);
        // Fixed thickness: the ratio is the message.
        assert.equal(g.fill.height, BAR.thickness);
        if (from === "left") {
          assert.equal(g.fill.x, BAR.x);
          close(g.rest.x, BAR.x + g.fill.width, "rest starts where the fill ends");
          assert.equal(g.capX, BAR.x + BAR.length);
        } else {
          close(g.fill.x + g.fill.width, BAR.x + BAR.length, "fill ends at the right");
          assert.equal(g.rest.x, BAR.x);
          assert.equal(g.capX, BAR.x);
        }
      }
    }
  }
});

test("a fed hour: the data gauge is full and nothing is hatched", () => {
  const c = byId(FX.fedHour);
  assert.equal(c.data.f, 1);
  assert.equal(c.data.starved, false);
  assert.equal(c.data.label, "100% fed");
  assert.equal(c.power.atWall, false);
  assert.match(c.fabric.label, /^\d+% comms tax$/);
  assert.match(c.cooling.label, /^1\/PUE \d+% to IT$/);
});

test("a starved hour: the shortfall is hatched and carries the idle-for-data number", () => {
  const s = FX.starvedHour;
  assert.ok(s.storageSupplyGbps < s.storageDemandGbps);
  const c = byId(s).data;
  assert.equal(c.starved, true);
  close(c.short, 1 - s.storageSupplyGbps / s.storageDemandGbps, "shortfall");
  const g = gaugeRects(c, { ...BAR, from: "right" });
  assert.ok(g.rest.width > 0);
  const idle = `${s.gpuIdleDataPct.toFixed(0)}% idle`;
  assert.ok(c.label.includes(idle), c.label);
  assert.ok(c.aria.includes(`${s.gpuIdleDataPct.toFixed(1)}%`), c.aria);
  // Spelled out at the plain levels, the same number.
  assert.ok(byId(s, 1).data.label.includes(`${s.gpuIdleDataPct.toFixed(0)}% waits`));
  assert.ok(byId(s, 1).data.label.length > c.label.length);
});

test("a capped hour: the power gauge is full and its cap is at the wall", () => {
  const s = FX.cappedHour;
  assert.equal(s.powerCapped, true);
  const c = byId(s).power;
  assert.ok(c.f > 0.9999, `f = ${c.f}`);
  assert.equal(c.atWall, true);
  // The cap acts through the clock (DCI-084), and the gauge says how far.
  assert.ok(s.clockFraction > 0.5 && s.clockFraction < 1, `clock ${s.clockFraction}`);
  const pct = `${(s.clockFraction * 100).toFixed(0)}%`;
  assert.equal(pct, "97%");
  assert.equal(c.label, `at the wall, clock ${pct}`);
  assert.equal(byId(s, 2).power.label, `at the power limit, clock ${pct}`);
  assert.ok(c.aria.includes(`capped at ${pct} of full`), c.aria);
});

test("a linear cap leaves the clock out of the power gauge", () => {
  const s = { ...FX.cappedHour, clockFraction: 1 };
  const c = byId(s).power;
  assert.equal(c.label, "at the wall");
  assert.equal(byId(s, 2).power.label, "at the power limit");
  assert.ok(c.aria.includes("utilization is cut"), c.aria);
  // An uncapped hour never mentions the clock.
  assert.equal(FX.fedHour.clockFraction, 1);
  assert.ok(!byId(FX.fedHour).power.label.includes("clock"));
});

test("the cooling gauge says what it is at every level", () => {
  for (const level of [1, 2, 3, 4, 5]) {
    const c = byId(FX.fedHour, level).cooling;
    assert.ok(c.aria.includes("1 / PUE") && c.aria.includes("not cooling capacity"));
  }
  assert.ok(byId(FX.fedHour, 3).cooling.label.startsWith("1/PUE"));
});

test("before training nothing is short and nothing divides by zero", () => {
  const s = FX.default[0];
  for (const c of couplings(s, 3)) {
    assert.ok(Number.isFinite(c.f) && Number.isFinite(c.short));
    assert.equal(c.starved, false);
  }
  assert.equal(byId(s).data.active, false);
  assert.equal(byId(s).fabric.f, 0);
});

test("after a failure the down cells are round((installed - online) / gpusPerRack)", () => {
  const s = FX.failedHour;
  const split = rackSplit(s, FX.failedRacks, FX.failedGpusPerRack);
  const expected = Math.round((s.gpusInstalled - s.gpusOnline) / FX.failedGpusPerRack);
  assert.ok(expected >= 1);
  assert.equal(split.down, expected);
  const cells = rackCells(split);
  assert.equal(cells.length, FX.failedRacks);
  assert.equal(cells.filter((k) => k === "down").length, expected);
  // Deterministic order: lit, then down at the end of the installed run, then empty.
  assert.deepEqual(cells, [...cells].sort((a, b) =>
    ["lit", "down", "empty"].indexOf(a) - ["lit", "down", "empty"].indexOf(b)));
  assert.ok(rackSentence(split).includes(`${expected} down`));
  assert.ok(rackSentence(split).includes(s.gpusOnline.toLocaleString("en-US")));
});

test("the rack split accounts for every cell on every hour of the default trace", () => {
  for (const s of FX.default) {
    const split = rackSplit(s, FX.racks, FX.gpusPerRack);
    assert.equal(split.lit + split.down + split.empty, FX.racks);
    assert.equal(split.down, Math.round((s.gpusInstalled - s.gpusOnline) / FX.gpusPerRack));
    assert.equal(split.lit + split.down, Math.round(s.gpusInstalled / FX.gpusPerRack));
    assert.ok(split.lit >= 0 && split.empty >= 0);
  }
  assert.deepEqual(rackSplit(null, 8, 72), { lit: 0, down: 0, empty: 8, gpusOnline: 0, gpusDown: 0 });
  // One failed GPU rounds to no down rack; the sentence still has the count.
  const one = { ...FX.fedHour, gpusOnline: FX.fedHour.gpusInstalled - 1 };
  assert.equal(rackSplit(one, FX.racks, FX.gpusPerRack).down, 0);
  assert.ok(rackSentence(rackSplit(one, FX.racks, FX.gpusPerRack)).includes("575 of 576"));
});

test("labels and stats clear 4.5:1 on the plate over any fill the view paints", () => {
  const fills = [LIMITING, ...STOPS.map(([, c]) => c)];
  for (let v = 0; v <= 100; v++) fills.push(statusColor(v));
  for (const fill of fills) {
    for (const text of [LABEL_COLOR, STAT_COLOR]) {
      const ratio = contrastOnPlate(text, fill);
      assert.ok(ratio >= 4.5, `${text} on plate over ${fill}: ${ratio.toFixed(2)}:1`);
    }
  }
  // The problem the plate fixes, from the spec: bare on the busy green the
  // same label was under 3:1.
  assert.ok(contrastOnFill(LABEL_COLOR, "#5fae4e") < 3);
  assert.ok(Math.abs(contrastOnFill(LABEL_COLOR, "#2596be") - 2.91) < 0.02);
});

test("the plate width estimate grows with the text and the font", () => {
  assert.equal(textWidth("", 2), 0);
  assert.ok(Math.abs(textWidth("abcd", 2) - 4.8) < 1e-9);
  assert.ok(Math.abs(textWidth("abcd", 2, 0.1) - 5.2) < 1e-9);
});
