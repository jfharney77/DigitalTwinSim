// DCI-317, DCI-292, DCI-287: the wording and the charging-window geometry,
// checked without a DOM.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  clockLine,
  factOrigin,
  factValue,
  governingPhrase,
  isDeviceRow,
  minutesLabel,
  postureLine,
  renderLead,
  sameDevice,
  sheetFor,
  takenW,
  windowBar,
} from "../src/deviceRows.ts";
import type { ConfigPreset, DeviceConfig, DeviceSheet, SimState } from "../src/types.ts";

const BASE: DeviceConfig = {
  product: "promax", formFactor: "laptop", cpuPl1W: 15, gpuTgpW: 0, npu: false, ramGb: 16,
  nvmeCount: 1, batteryWh: 54, batteryHealthPct: 100, chargerW: 30, psuCapacityW: 1000,
};
const PV14: DeviceConfig = { ...BASE, restW: 5, sinkMinW: 27, sinkMaxW: 53 };
const step = (over: Partial<SimState>) => ({ cpuPowerW: 9.4, gpuPowerW: 38, ...over }) as SimState;

test("a plain build is not a device row, and a build with any device figure is", () => {
  assert.equal(isDeviceRow(BASE), false);
  assert.equal(isDeviceRow(PV14), true);
  assert.equal(isDeviceRow({ ...BASE, convertible: true }), true);
  assert.equal(isDeviceRow({ ...BASE, gpuCores: 2560 }), true);
});

test("the same machine on another charger is still the same device", () => {
  assert.equal(sameDevice(PV14, { ...PV14, chargerW: 100, ramGb: 32 }), true);
  assert.equal(sameDevice(PV14, { ...PV14, sinkMaxW: 60 }), false);
  const sheet = { id: "pv", presetIds: ["pv14-30w"] } as DeviceSheet;
  const presets = [{ id: "pv14-30w", config: PV14 }, { id: "other", config: BASE }] as ConfigPreset[];
  assert.equal(sheetFor({ ...PV14, chargerW: 65 }, [sheet], presets)?.id, "pv");
  assert.equal(sheetFor(BASE, [sheet], presets), null);
});

test("the posture line names the watts, the limit and the material", () => {
  const held = step({ posture: "tablet-held", postureBudgetW: 9.35, governingLimit: "posture-budget", touchedMaterial: "aluminium" });
  assert.equal(
    postureLine(held),
    "Tablet, held: processor 9.40 W of a 9.35 W budget, held by the posture's budget; aluminium against the skin",
  );
  const desk = step({ cpuPowerW: 17, posture: "desk", postureBudgetW: 17, governingLimit: "base-power", touchedMaterial: null });
  assert.match(postureLine(desk)!, /held by the processor's base power; palm rest material not stated$/);
  assert.equal(postureLine(step({})), null);
  assert.equal(governingPhrase(step({ governingLimit: "skin-cap" })), "the skin cap");
});

test("the wider chip's lead is the ratio of the two render rates", () => {
  const a = step({ renderRatePct: 71.3, gpuClockPct: 71.3 });
  const b = step({ renderRatePct: 83.5, gpuClockPct: 64.2 });
  assert.equal(renderLead(a, b), "1.17×");
  assert.equal(renderLead(a, step({})), null);
  assert.equal(
    clockLine(b, 3328),
    "3,328 cores at 38 W: clock 64% of the ceiling (held below its clock ceiling by power), render rate 83.5",
  );
  assert.equal(clockLine(a, null), null);
});

test("the laptop takes nothing under the floor and no more than the ceiling", () => {
  assert.deepEqual([20, 27, 30, 53, 65, 100].map((w) => takenW(w, 27, 53)), [0, 27, 30, 53, 53, 53]);
  assert.equal(takenW(240, null, null), 240);
});

test("the window bar places the band, the taken part and the system tick on one scale", () => {
  const b = windowBar(100, 27, 53, 9, 216);
  assert.equal(b.scaleW, 108);
  assert.deepEqual(b.band, { x: 54, w: 52 });
  assert.equal(b.charger.w, 200);
  assert.equal(b.taken.w, 106);
  assert.equal(b.systemX, 18);
  assert.equal(b.note, "the laptop takes 53 W of the 100 W; 44 W is left for the pack");
  assert.equal(windowBar(30, 27, 53, 60, 200).note, "all 30 W is used; the pack supplies 30 W");
  const low = windowBar(20, 27, 53, 9, 200);
  assert.equal(low.taken.w, 0);
  assert.match(low.note, /^20 W is under the 27 W floor: the model takes nothing from it/);
});

test("minutes and facts read the usual way", () => {
  assert.equal(minutesLabel(108), "1 h 48 min");
  assert.equal(minutesLabel(51.5), "52 min");
  assert.equal(minutesLabel(null), "does not charge");
  assert.equal(factValue(1429.99, "USD"), "$1,429.99");
  assert.equal(factValue(1166.05, "GBP"), "£1,166.05");
  assert.equal(factValue(2560, "CUDA cores"), "2,560 CUDA cores");
  assert.equal(factValue("aluminium", ""), "aluminium");
  assert.equal(factOrigin("dell.com UK product page", false), "dell.com (UK)");
  assert.equal(factOrigin("estimate: x", true), "estimate");
});

// --- DCI-305, DCI-282, DCI-297 -------------------------------------------------
import {
  adapterBar, adapterLine, allowanceCell, chargeLine, supplyLine, tempScale,
} from "../src/deviceRows.ts";

test("new rows are device rows, and a plain tower is not", () => {
  assert.equal(isDeviceRow({ ...BASE, chargeCurve: "express" }), true);
  assert.equal(isDeviceRow({ ...BASE, adapterId: "dell-gan-100w" }), true);
  assert.equal(isDeviceRow({ ...BASE, formFactor: "desktop" }), false);
  assert.equal(isDeviceRow({ ...BASE, formFactor: "desktop", psuClass: "platinum" }), true);
  assert.equal(sameDevice({ ...BASE, adapterId: "dell-gan-100w" }, BASE), false);
  assert.equal(sameDevice({ ...BASE, chargeCurve: "express" }, BASE), false);
  assert.equal(factOrigin("quoted, not re-read: a reseller's copy", false), "quoted, not re-read");
});

test("the charge line gives the watts as a C-rate of today's pack", () => {
  assert.equal(chargeLine(step({ chargeW: 54.4, batteryPct: 27.69 }), 68, 100), null);
  assert.equal(
    chargeLine(step({ chargeW: 54.4, batteryPct: 27.69, chargeStage: "cc" }), 68, 100),
    "54.4 W into a 68 Wh pack is 0.80 C at 28%: constant rate, below the knee",
  );
  assert.equal(
    chargeLine(step({ chargeW: 27.5, batteryPct: 90.41, chargeStage: "cv" }), 68, 100),
    "27.5 W into a 68 Wh pack is 0.40 C at 90%: tapering, above the knee",
  );
  assert.equal(chargeLine(step({ chargeW: 0, batteryPct: 100, chargeStage: "done" }), 68, 100),
    "Pack at 100%, full: charging has ended");
});

test("the adapter bar: the loss sliver follows the delivered part, on one scale", () => {
  const b = adapterBar(100, 8.7, 100, 320);
  assert.equal(Math.round(b.scaleW), 112);
  assert.equal(Math.round(b.out), 286);
  assert.equal(Math.round(b.loss), 25);
  assert.equal(Math.round(b.ratedX), 286);
  const light = adapterBar(45, 3.08, 100, 320);
  assert.ok(light.out + light.loss < light.ratedX);
  assert.equal(adapterBar(0, 0.1, 100, 320).out, 0);
});

test("the temperature scale keeps the surface between the room and the top", () => {
  const t = tempScale(63.3, 22, 75.5, 320);
  assert.equal(t.loC, 20);
  assert.equal(t.hiC, 90);
  assert.ok(t.roomX < t.x && t.x < t.steadyX && t.steadyX < 320);
  const hot = tempScale(79, 22, 127.8, 320);
  assert.equal(hot.hiC, 132.8);
  assert.ok(hot.x < hot.steadyX);
});

test("the adapter line and the supply line", () => {
  assert.equal(adapterLine(step({}), 22), null);
  assert.equal(
    adapterLine(step({ adapterLossW: 8.7, adapterWallW: 108.7, adapterSurfaceC: 55.54 }), 22),
    "100 W out, 8.7 W lost in the adapter (92.0%), 108.7 W at the wall; surface 55.5 °C, 33.5 K above the room",
  );
  assert.equal(
    adapterLine(step({ adapterLossW: 0.1, adapterWallW: 0.1, adapterSurfaceC: 30 }), 22),
    "Nothing drawn: 0.1 W at the wall, surface 30.0 °C",
  );
  assert.equal(supplyLine(step({ poweredOn: true, systemPowerW: 382.1 }), 360),
    "382 W of DC load on a 360 W supply: 22 W over the rating");
  assert.equal(supplyLine(step({ poweredOn: true, systemPowerW: 241.2 }), 360),
    "241 W of DC load on a 360 W supply: 119 W spare");
  assert.equal(supplyLine(step({ poweredOn: false, systemPowerW: 0 }), 360), null);
});

test("a ledger cell reads as fits, held or refused", () => {
  assert.equal(allowanceCell({ allowanceW: 270, turboHeldW: 0, refused: false }), "270 W: full turbo fits");
  assert.equal(allowanceCell({ allowanceW: 125, turboHeldW: 57, refused: false }), "125 W: 57 W of turbo held");
  assert.equal(allowanceCell({ allowanceW: 25, turboHeldW: 157, refused: true }), "25 W: under base power, not a build");
});
