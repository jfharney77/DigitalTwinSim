// DCI-065: the hot-spare arithmetic and the per-supply view, checked without
// a DOM. Run with `npm test` (node --test). The figures are saved from the
// engine and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  breakEvenW,
  hotSpareOn,
  hotSpareReadout,
  normalizeConfig,
  pairWallW,
  psuText,
  psuViews,
  savingW,
} from "../src/hotSpare.ts";
import type { Curve } from "../src/hotSpare.ts";
import type { ConstantInfo, ServerConfig, SimState } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/hot-spare.json", import.meta.url), "utf8"),
) as {
  curve: Curve;
  wakeFraction: number;
  sleepFraction: number;
  config: ServerConfig;
  sharedConfig: ServerConfig;
  frames: Record<string, SimState>;
  killed: Record<string, SimState>;
  shared: Record<string, SimState>;
  table: { dcW: number; sharedW: number; spareW: number }[];
  breakEven: { capW: number; sleepW: number; dcW: number }[];
};

const k = (value: number): ConstantInfo => ({ value, unit: "", source: "", estimated: false, blurb: "" });
const CONSTANTS = {
  psu_hot_spare_wake_fraction: k(FX.wakeFraction),
  psu_hot_spare_sleep_fraction: k(FX.sleepFraction),
};

test("wall power for both modes is the engine's, row by row", () => {
  for (const row of FX.table) {
    assert.ok(Math.abs(pairWallW(FX.curve, row.dcW, 1400, false) - row.sharedW) < 0.001, `shared ${row.dcW}`);
    assert.ok(Math.abs(pairWallW(FX.curve, row.dcW, 1400, true) - row.spareW) < 0.001, `spare ${row.dcW}`);
  }
  assert.ok(Math.abs(savingW(FX.curve, 400, 1400) - 13.2) < 0.1);
  assert.ok(savingW(FX.curve, 900, 1400) < 0);
});

test("break-even loads are the engine's for every supply size", () => {
  for (const row of FX.breakEven) {
    assert.equal(breakEvenW(FX.curve, row.capW, row.sleepW, FX.wakeFraction), row.dcW, JSON.stringify(row));
  }
});

test("a hot-spare trace names what each supply is doing", () => {
  const asleep = psuViews(FX.frames["299"], FX.config);
  assert.deepEqual(asleep.map((v) => v.status), ["active", "asleep"]);
  assert.equal(asleep[0].loadPct, FX.frames["299"].psuLoadPct);
  assert.equal(psuText(asleep[1]), "PSU 2 is asleep (hot spare)");
  const awake = psuViews(FX.frames["659"], FX.config);
  assert.deepEqual(awake.map((v) => v.status), ["active", "active"]);
  assert.equal(awake[0].loadPct, awake[1].loadPct);
  // The same DC load to within a watt, in the two states.
  assert.ok(Math.abs(FX.frames["299"].dcPowerW - FX.frames["659"].dcPowerW) < 1);
  const failed = psuViews(FX.killed["60"], FX.config);
  assert.deepEqual(failed.map((v) => v.status), ["failed", "active"]);
});

test("a shared-mode trace gets bars on both supplies and a failure on PSU 2", () => {
  assert.equal(FX.shared["59"].psuStatus, undefined);
  const both = psuViews(FX.shared["59"], FX.sharedConfig);
  assert.deepEqual(both.map((v) => v.status), ["active", "active"]);
  assert.equal(both[1].loadPct, FX.shared["59"].psuLoadPct);
  const one = psuViews(FX.shared["60"], FX.sharedConfig);
  assert.deepEqual(one.map((v) => v.status), ["active", "failed"]);
  const single = psuViews(FX.shared["59"], { ...FX.sharedConfig, psuCount: 1, redundancy: "1+0" });
  assert.equal(single[1].status, "absent");
});

test("the readout states the thresholds, the state and the saving", () => {
  assert.equal(hotSpareReadout(FX.shared["59"], FX.sharedConfig, CONSTANTS, FX.curve), null);
  const up = hotSpareReadout(FX.frames["299"], FX.config, CONSTANTS, FX.curve)!;
  assert.equal(up.wakeW, 700);
  assert.equal(up.sleepW, 560);
  assert.equal(up.state, "PSU 2 asleep · wakes above 700 W");
  assert.ok(up.savedNowW > 9 && up.savedNowW < 11);
  const down = hotSpareReadout(FX.frames["659"], FX.config, CONSTANTS, FX.curve)!;
  assert.equal(down.state, "both awake · one sleeps below 560 W");
  assert.equal(down.savedNowW, 0);
  const costly = hotSpareReadout(FX.frames["100"], { ...FX.config, psuSleepW: 20 }, CONSTANTS, FX.curve)!;
  assert.equal(costly.neverPays, true);
  assert.ok(costly.savedNowW < 0);
  const three = hotSpareReadout(FX.frames["100"], { ...FX.config, psuSleepW: 3 }, CONSTANTS, FX.curve)!;
  assert.equal(three.breakEvenW, 115);
  assert.equal(three.neverPays, false);
});

test("a build at the defaults is sent without the hot-spare settings", () => {
  const base = FX.sharedConfig;
  assert.equal("psuMode" in base, false);
  assert.deepEqual(normalizeConfig({ ...base, psuMode: "shared", primaryPsu: "psu-a", psuSleepW: 0 }), base);
  const on = normalizeConfig({ ...base, psuMode: "hot-spare" });
  assert.deepEqual(on, { ...base, psuMode: "hot-spare", primaryPsu: "psu-a", psuSleepW: 0 });
  assert.deepEqual(on, FX.config);
  assert.equal(hotSpareOn(on), true);
  assert.equal(hotSpareOn({ ...on, psuCount: 1, redundancy: "1+0" }), false);
  // A sleep draw alone is kept, so switching the mode back on restores it.
  assert.equal(normalizeConfig({ ...base, psuSleepW: 4 }).psuMode, "shared");
});
