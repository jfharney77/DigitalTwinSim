// DCI-158: the thermal panel's words. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { fanText, fleetText, headline, liquidText, rowAt } from "../src/thermalChart.ts";
import type { ThermalResponse, ThermalRow } from "../src/types.ts";

const r = (tIn: number, i: number | null, e: number | null, k: number | null): ThermalRow => ({
  tIn, intakeSpeed: 0.5, intakeFanW: i, intakeCaseC: 70, exhaustSpeed: 0.7,
  exhaustFanW: e, exhaustCaseC: 70, exhaustPreheatK: k,
});
// The backend's numbers (backend/tests/test_thermal.py pins them).
const DATA: ThermalResponse = {
  inputs: [], rows: [r(27, 105, 325, 11.2), r(40, 404, null, null), r(46, null, null, null)],
  intakeCeilingC: 45, exhaustCeilingC: 35.3, exhaustMinimiser: 1.87, typicalInletC: 27,
  flGapW: 780, fleetSwitches: 768, fleetEndpoints: 131072, fleetOrientationMwhYear: 1480.1,
  note: "",
};

test("at 27 °C the hot-aisle direction pays more", () => {
  assert.match(headline(DATA, rowAt(DATA, 27)!), /105 W .* cold aisle and 325 W .* 11.2 K warmer/);
});

test("above each ceiling the panel says so", () => {
  assert.match(headline(DATA, rowAt(DATA, 40)!), /stops at 35.3 °C/);
  assert.match(headline(DATA, rowAt(DATA, 46)!), /neither direction/);
  assert.equal(fanText(null, 35.3), "no fan speed is enough above 35.3 °C");
});

test("the liquid comparison is fans only and the fleet figure is quoted", () => {
  assert.match(liquidText(DATA, rowAt(DATA, 27)!), /^Fans only.*780 W, the worst case; here it saves 105 W/);
  assert.match(fleetText(DATA), /131,072-endpoint fabric's 768 switches .* 1,480.1 MWh/);
});
