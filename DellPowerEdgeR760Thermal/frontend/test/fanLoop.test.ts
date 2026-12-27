// DCI-098: the fan-loop helpers, checked without a DOM (node --test).
import { test } from "node:test";
import assert from "node:assert/strict";
import { normalizeFanLoop, sparkPath, stillMovingText } from "../src/fanLoop.ts";
import type { ServerConfig } from "../src/types.ts";

const BASE: ServerConfig = {
  sockets: 2, cpuTdpW: 250, heatsink: "high-performance", fanKit: "standard",
  dimms: 16, chassis: "24x2.5", drives: 8, gpusDoubleWide: 0,
  accelsSingleWide: 0, ioCardW: 25, psuCount: 2, psuCapacityW: 1400,
  redundancy: "1+1",
};

test("default fan-loop settings are stripped, so the request bytes do not change", () => {
  const out = normalizeFanLoop({ ...BASE, fanController: "integral", sensorLagS: 0, fanLagS: 0 });
  assert.deepEqual(out, BASE);
  assert.equal(JSON.stringify(normalizeFanLoop(BASE)), JSON.stringify(BASE));
});

test("any non-default setting writes all three", () => {
  const out = normalizeFanLoop({ ...BASE, fanController: "pi" });
  assert.equal(out.fanController, "pi");
  assert.equal(out.sensorLagS, 0);
  assert.equal(out.fanLagS, 0);
  const lagged = normalizeFanLoop({ ...BASE, fanLagS: 3 });
  assert.equal(lagged.fanController, "integral");
  assert.equal(lagged.fanLagS, 3);
});

test("sparkPath maps lo to the bottom and hi to the top, one point per tick", () => {
  const p = sparkPath([0, 50, 100], 100, 40, 0, 100);
  assert.equal(p, "M0.0,40.0 L50.0,20.0 L100.0,0.0");
  assert.equal(sparkPath([], 10, 10, 0, 1), "");
  // Clamped outside the range.
  assert.equal(sparkPath([-5, 200], 10, 10, 0, 100), "M0.0,10.0 L10.0,0.0");
});

test("only the default controller is said to hunt", () => {
  assert.match(stillMovingText(undefined), /hunting/);
  assert.match(stillMovingText("integral"), /hunting/);
  assert.doesNotMatch(stillMovingText("pi"), /hunting/);
});
