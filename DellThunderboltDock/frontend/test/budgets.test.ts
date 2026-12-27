// DCI-276: the drawing helpers, on figures copied from the trace's own steps.
import { test } from "node:test";
import assert from "node:assert/strict";
import { laneFill, pour, strokeFor, wattEdges } from "../src/budgets.ts";
import type { DockState } from "../src/types";

const step = (o: Partial<DockState>) =>
  ({ displayGbps: 0, pcieGbps: 0, ethernetGbps: 0, usbGbps: 0, upstreamGbps: 0,
     linkDownGbps: 0, linkUpGbps: 0, bandwidthBoost: false, ...o }) as DockState;
const s8 = step({ linkDownGbps: 80, linkUpGbps: 80, displayGbps: 64, usbGbps: 0.5 });
const s9 = step({ linkDownGbps: 120, linkUpGbps: 40, bandwidthBoost: true, displayGbps: 96, usbGbps: 0.5 });
const s11 = step({ ...s9, adapterWatts: 314.5, hostWatts: 280, downstreamWatts: 16.5, dockWatts: 18,
  pcieGbps: 10.8, ethernetGbps: 2.5, upstreamGbps: 1.6 });
const sum = (xs: { gbps: number }[]) => xs.reduce((a, x) => a + x.gbps, 0);

test("step 11 edges carry the trace's watts, adapter widest, ports narrowest", () => {
  const e = wattEdges(s11);
  assert.deepEqual(e.map((x) => x.watts), [314.5, 280, 280, 280, 16.5]);
  const w = e.map((x) => strokeFor(x.watts));
  assert.equal(Math.max(...w), w[0]);
  assert.equal(Math.min(...w), w[4]);
});
test("one watt stays visible and nothing draws nothing", () => {
  assert.ok(strokeFor(1) > 0.3);
  assert.equal(strokeFor(0), 0);
});
test("lanes: none before the link, 2/2 at step 8, 3/1 at step 9", () => {
  assert.equal(laneFill(step({})).lanesDown, 0);
  assert.deepEqual([laneFill(s8).lanesDown, laneFill(s8).lanesUp], [2, 2]);
  assert.deepEqual([laneFill(s9).lanesDown, laneFill(s9).lanesUp], [3, 1]);
  assert.equal(laneFill(s8).down[0].gbps, 64);
  assert.equal(laneFill(s9).down[0].gbps, 96);
});
test("pouring keeps every gigabit and never overfills a lane", () => {
  for (const s of [s8, s9, s11]) {
    const f = laneFill(s);
    const p = pour(f.down, 0);
    assert.ok(Math.abs(sum(p) - sum(f.down)) < 1e-9);
    for (const x of p) assert.ok(x.start + x.gbps <= 40 + 1e-9 && x.lane < f.lanesDown);
  }
});
