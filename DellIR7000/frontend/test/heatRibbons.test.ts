// DCI-246. Run with `npm test`. The steps are saved from the backend and kept
// current by backend/tests/test_heat_ledger.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  FULL_WIDTH,
  gaugeFill,
  heatRibbons,
  idleText,
  kilowatts,
  type LedgerStep,
} from "../src/heatRibbons.ts";

const steps: (LedgerStep & { phase: string })[] = JSON.parse(
  readFileSync(new URL("./fixtures/steps.json", import.meta.url), "utf8"),
);
const regions = [
  { id: "coldplate-b1", kind: "coldplate", x: 14, w: 60 },
  { id: "manifold-return", kind: "manifold", x: 77, w: 9 },
  { id: "door", kind: "airdoor", x: 88, w: 10 },
];
const loaded = steps.filter((s) => s.itLoadWatts > 0);

test("the two ribbons close the bar on every loaded step", () => {
  assert.equal(loaded.length, 3);
  for (const s of loaded) {
    const g = heatRibbons(s, regions)!;
    assert.ok(Math.abs(g.liquid.width + g.air.width - g.bar.width) < 1e-9, s.phase);
    // They land side by side: no gap and no overlap.
    assert.equal(g.air.toX, g.liquid.toX + g.liquid.width);
    assert.equal(g.liquid.toX, g.bar.x);
  }
  const full = heatRibbons(loaded[2], regions)!;
  assert.ok(Math.abs(full.bar.width - FULL_WIDTH) < 1e-9);
});

test("the liquid share, and the 85% line it clears", () => {
  const g = loaded.map((s) => heatRibbons(s, regions)!);
  assert.deepEqual(g.map((x) => x.share.toFixed(3)), ["0.917", "0.913", "0.909"]);
  for (const x of g) assert.ok(x.liquid.toX + x.liquid.width > x.floorX);
});

test("coolant moves for three steps with no ribbon drawn", () => {
  const idle = steps.filter((s) => s.flowLpm > 0 && !heatRibbons(s, regions));
  assert.deepEqual(idle.map((s) => s.phase), ["pump", "verify", "airdoor"]);
  for (const s of idle) assert.match(idleText(s), /moving at 80 L\/min/);
});

test("the gauge reads the backend's rise", () => {
  assert.deepEqual(loaded.map((s) => s.riseK.toFixed(2)), ["10.05", "10.05", "10.08"]);
  assert.equal(gaugeFill(0), 0);
  assert.equal(gaugeFill(99), 1);
});

test("labels carry the true value however thin the ribbon", () => {
  assert.equal(kilowatts(loaded[0].airWatts), "5 kW");
  assert.ok(heatRibbons(loaded[0], regions)!.air.width > 1);
});
