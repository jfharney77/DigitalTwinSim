// DCI-191: the map's glyph counts against the engine's trace. Run with
// `npm test` (node --test). The trace is saved from the engine and kept
// current by backend/tests/test_engine.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  coreCells,
  departed,
  drawnCores,
  oldLook,
  pipCells,
  ruler,
  share,
  trayCells,
  wayBackLabel,
} from "../src/nodeGlyphs.ts";
import type { ConsolidateState, FaultState, NodeRegion } from "../src/types.ts";

const trace = JSON.parse(
  readFileSync(new URL("./fixtures/trace.json", import.meta.url), "utf8"),
) as ConsolidateState[];

const old = (i: number) => ({ x: 3, y: 6 + 4 * i, w: 22, h: 3.6 }) as NodeRegion;
const cpu = { x: 60, y: 8, w: 13, h: 15 } as NodeRegion;

test("pips equal the ledger on every step", () => {
  for (const s of trace) {
    const onOld = s.oldPerServer.reduce((sum, n, i) => sum + pipCells(old(i), n).length, 0);
    assert.equal(onOld, s.workloadsOnOld);
    assert.equal(trayCells(s.workloadsOnNew).length, s.workloadsOnNew);
  }
});

test("filled cells equal the committed cores, split over two processors", () => {
  for (const s of trace) {
    const cells = [0, 1].flatMap((i) =>
      coreCells(cpu, share(s.coresCommittedNew, i), share(s.coresOnlineNew, i)),
    );
    assert.equal(cells.length, s.coresOnlineNew);
    assert.equal(cells.filter((c) => c.committed).length, s.coresCommittedNew);
  }
  assert.equal(coreCells(cpu, 0, 0).length, 0);
  assert.deepEqual([share(416, 0), share(416, 1), share(32, 0)], [208, 208, 16]);
});

test("every pip and cell sits inside its region", () => {
  const pairs = [
    [old(0), pipCells(old(0), 8)],
    [cpu, coreCells(cpu, 256, 256)],
  ] as const;
  for (const [region, glyphs] of pairs) {
    for (const g of glyphs) {
      assert.ok(g.x >= region.x && g.x + g.size <= region.x + region.w);
      assert.ok(g.y >= region.y && g.y + g.size <= region.y + region.h);
    }
  }
});

test("the way back is named at steps 6 and 7 only", () => {
  const labels = trace.map(wayBackLabel);
  assert.deepEqual(labels.flatMap((l, i) => (l ? [i] : [])), [6, 7]);
  assert.equal(labels[6], "WAY BACK · 13 × 250 W = 3,250 W");
});

test("how each old server is drawn", () => {
  assert.equal(oldLook(trace[5], 0), "wayback");
  assert.equal(oldLook(trace[5], 1), "loaded");
  assert.ok(trace[7].oldPerServer.every((_, i) => oldLook(trace[7], i) === "wayback"));
  assert.equal(oldLook(trace[8], 0), "retired");
  assert.equal(oldLook(trace[9], 0), "pulled");
  assert.deepEqual([departed(trace[4], trace[5]), departed(trace[5], trace[6])], [8, 96]);
});

test("the ruler reads 26, 29, then 3 rack units", () => {
  assert.deepEqual([0, 1, 9].map((i) => ruler(trace[i].rackUnitsOccupied).height), [52, 58, 6]);
});

const fault = JSON.parse(
  readFileSync(new URL("./fixtures/fault.json", import.meta.url), "utf8"),
) as FaultState[];

test("a fault trace draws only the opened server's cores, and no old row", () => {
  assert.deepEqual(fault.map((s) => drawnCores(s).committed), [208, 208, 340, 340, 340]);
  assert.ok(fault.every((s) => drawnCores(s).online === 512));
  assert.ok(fault.every((s) => s.oldPerServer.every((_, i) => oldLook(s, i) === "pulled")));
  assert.ok(fault.every((s) => trayCells(s.workloadsOnNew + s.workloadsDown).length === 104));
});
