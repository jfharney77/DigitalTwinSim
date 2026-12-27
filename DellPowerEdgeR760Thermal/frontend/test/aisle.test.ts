// DCI-078: the aisle request normalisation and readout, checked without a DOM.
import { test } from "node:test";
import assert from "node:assert/strict";
import { aisleOn, aisleReadout, normalizeEnvironment } from "../src/aisle.ts";
import type { Environment, SimState } from "../src/types.ts";

const BASE: Environment = { inletC: 22, altitudeM: 0, recirculationPct: 0, blockedIntakePct: 0 };

test("a default environment is sent without the aisle settings", () => {
  assert.deepEqual(normalizeEnvironment(BASE), BASE);
  assert.deepEqual(
    normalizeEnvironment({ ...BASE, recirculationMode: "fixed", rowServers: 20, supplyRatio: 1, leakAreaM2: 0.03 }),
    BASE,
  );
});

test("setting any one writes all four", () => {
  const env = normalizeEnvironment({ ...BASE, supplyRatio: 0.5 });
  assert.deepEqual(env, { ...BASE, recirculationMode: "fixed", rowServers: 20, supplyRatio: 0.5, leakAreaM2: 0.03 });
  assert.equal(aisleOn(env), false);
  assert.equal(aisleOn({ ...BASE, recirculationMode: "aisle" }), true);
});

test("the readout names what leaks", () => {
  assert.equal(aisleReadout({ t: 0 } as SimState), null);
  const starved = aisleReadout({
    aislePressurePa: -12.1, recircPct: 34.4, recircM3S: 0.2742, bypassM3S: 0,
    aisleSupplyM3S: 0.5234, aisleServerM3S: 0.7976, aisleBistable: false,
  } as SimState);
  assert.equal(starved?.state, "starved");
  assert.match(starved!.leakText, /0\.274 m³\/s of exhaust coming in \(52% of the supply\)/);
  const fed = aisleReadout({
    aislePressurePa: 1.0, recircPct: 0, recircM3S: 0, bypassM3S: 0.0786,
    aisleSupplyM3S: 0.7476, aisleServerM3S: 0.669, aisleBistable: false,
  } as SimState);
  assert.equal(fed?.state, "pressurised");
  assert.match(fed!.leakText, /bypassing the servers \(11% of the supply\)/);
});
