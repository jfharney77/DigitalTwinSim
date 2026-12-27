// TI-104: which cap is in force, and the bar's arithmetic.
import { test } from "node:test";
import assert from "node:assert/strict";
import { capAt, capBudget } from "../src/powerCap.ts";
import type { SimState } from "../src/types.ts";

const tick = (powerCapW: number | null, acPowerW: number): SimState =>
  ({
    powerCapW, acPowerW, dcPowerW: 1110, cpuPowerW: 600, gpuPowerW: 0, fanPowerW: 150,
    drivePowerW: 90, dimmPowerW: 110, ioPowerW: 100, platformPowerW: 60,
  }) as SimState;

test("events change the cap in force, and zero removes it", () => {
  const events = [
    { atS: 500, action: "set-power-cap" as const, value: 0 },
    { atS: 200, action: "set-power-cap" as const, value: 900 },
  ];
  assert.equal(capAt(null, events, 100), null);
  assert.equal(capAt(1200, events, 100), 1200);
  assert.equal(capAt(1200, events, 200), 900);
  assert.equal(capAt(1200, events, 500), null);
});

test("the bar adds up to the cap when the draw is under it", () => {
  const b = capBudget(tick(1200, 1176))!;
  assert.equal(b.overW, 0);
  assert.equal(b.capAtShare, 1);
  assert.ok(Math.abs(b.segments.reduce((a, s) => a + s.watts, 0) - 1200) < 1e-9);
  assert.equal(b.segments.find((s) => s.id === "unused")?.watts, 24);
  assert.equal(b.segments.find((s) => s.id === "gpu"), undefined);
});

test("over the cap the bar runs past the cap mark", () => {
  const b = capBudget(tick(800, 1176))!;
  assert.equal(b.overW, 376);
  assert.ok(b.capAtShare < 1);
  assert.equal(b.segments.find((s) => s.id === "unused"), undefined);
});

test("no cap, no bar", () => {
  assert.equal(capBudget(tick(null, 1176)), null);
  assert.equal(capBudget(null), null);
});
