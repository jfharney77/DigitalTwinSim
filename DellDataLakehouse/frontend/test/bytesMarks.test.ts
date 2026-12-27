// DCI-396 and DCI-398: the marks on the query-path map, on the engine's own
// figures. Run with `npm test` (node --test). The fixture is saved from the
// engine and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  fmtGb,
  ghostBar,
  joinMarkSizes,
  joinMarksText,
  leftGb,
  pipeTitle,
  pipeWidths,
  scannedSources,
  sourceLines,
  stayHomeBar,
  trafficShare,
} from "../src/bytesMarks.ts";

const { ledger, trace, plans, workers } = JSON.parse(
  readFileSync(new URL("./fixtures/bytes.json", import.meta.url), "utf8"),
) as {
  ledger: { id: string; name: string; regionId: string; rowsM: number; atRestGb: number; movedGb: number }[];
  trace: { step: number; phase: string; rowsLeftAtSourceM: number; rowsMovedToEngineM: number; copiedToWarehouseGb: number }[];
  plans: { id: string; shuffledGb: number; peakGbPerWorker: number; ran: boolean }[];
  workers: number;
};
const [orders, customers, returns] = ledger;
const ALL = new Set(["orders", "customers", "returns"]);
const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);

test("the scan reaches one more source on each scan step, in ledger order", () => {
  const seen = trace.map((s) => [...scannedSources(s, ledger)].join(","));
  assert.deepEqual(seen, [
    "", "", "", "",
    "orders",
    "orders,customers",
    "orders,customers,returns",
    "orders,customers,returns",
    "orders,customers,returns",
    "orders,customers,returns",
  ]);
  assert.equal(scannedSources(null, ledger).size, 0);
  // A scan step is exactly where the set grows.
  trace.forEach((s, i) => {
    const grew = i > 0 && scannedSources(s, ledger).size > scannedSources(trace[i - 1], ledger).size;
    assert.equal(grew, s.phase === "scan");
  });
});

test("no pipe before its scan", () => {
  assert.deepEqual(pipeWidths(ledger, new Set(), 5, 0.3), { orders: 0, customers: 0, returns: 0 });
  assert.deepEqual(pipeWidths(ledger, new Set(["orders"]), 5, 0.3), {
    orders: (5 * 48) / 90, customers: 0, returns: 0,
  });
});

test("48, 0.32 and 90 GB give 53.3%, the minimum and all of the widest pipe", () => {
  const w = pipeWidths(ledger, ALL, 5, 0.3);
  near(w.returns, 5);
  near(w.orders / 5, 48 / 90);
  assert.equal((100 * w.orders / 5).toFixed(1), "53.3");
  assert.equal(w.customers, 0.3); // 0.32 / 90 of 5 is 0.018, under the hairline
  assert.ok(w.returns > 1.8 * w.orders && w.returns < 2 * w.orders);
});

test("the widths are linear above the minimum and never negative", () => {
  for (const max of [1, 3, 5, 9]) {
    const w = pipeWidths(ledger, ALL, max, 0);
    near(w.orders / w.returns, 48 / 90);
    near(w.customers / w.returns, 0.32 / 90);
  }
  const none = [{ ...orders, movedGb: 0 }];
  assert.deepEqual(pipeWidths(none, new Set(["orders"]), 5, 0.3), { orders: 0.3 });
});

test("shares of the traffic", () => {
  assert.deepEqual(ledger.map((s) => trafficShare(s, ledger).toFixed(1)), ["34.7", "0.2", "65.1"]);
  near(ledger.reduce((sum, s) => sum + trafficShare(s, ledger), 0), 100);
  // The CSV table is 1.8% of the bytes at rest.
  assert.equal(((100 * returns.atRestGb) / (orders.atRestGb + customers.atRestGb + returns.atRestGb)).toFixed(1), "1.8");
});

test("what never left matches the ledger to two decimals", () => {
  assert.deepEqual(ledger.map(leftGb), [4752, 19.68, 0]);
  assert.deepEqual(ledger.map((s) => fmtGb(leftGb(s))), ["4,752", "19.68", "0"]);
});

test("the stay-home bars share a log scale and split by the true share", () => {
  const bars = ledger.map((s) => stayHomeBar(s, 4800, 9, 0.35));
  near(bars[0].total, 9);
  near(bars[1].total, (9 * Math.log10(21)) / Math.log10(4801));
  near(bars[2].total, (9 * Math.log10(91)) / Math.log10(4801));
  assert.ok(bars[0].total > bars[2].total && bars[2].total > bars[1].total);
  for (const b of bars) near(b.left + b.moved, b.total);
  // 1% and 1.6% moved: both under the sliver, so both are drawn at it.
  assert.equal(bars[0].moved, 0.35);
  assert.equal(bars[1].moved, 0.35);
  assert.deepEqual(bars.map((b) => b.movedPct.toFixed(1)), ["1.0", "1.6", "100.0"]);
});

test("the CSV bar has no left-at-source segment", () => {
  const bar = stayHomeBar(returns, 4800, 9, 0.35);
  assert.equal(bar.left, 0);
  assert.equal(bar.moved, bar.total);
  assert.equal(bar.leftGb, 0);
});

test("a table nothing moved from has no moved segment", () => {
  const bar = stayHomeBar({ ...orders, movedGb: 0 }, 4800, 9, 0.35);
  assert.equal(bar.moved, 0);
  near(bar.left, 9);
});

test("the text in a source block", () => {
  assert.deepEqual(sourceLines(orders, ledger, false), ["4,800 GB at rest"]);
  assert.deepEqual(sourceLines(orders, ledger, true), ["48 GB moved, 34.7% of traffic", "4,752 GB never left"]);
  assert.deepEqual(sourceLines(customers, ledger, true), ["0.32 GB moved, 0.2% of traffic", "19.68 GB never left"]);
  assert.deepEqual(sourceLines(returns, ledger, true), ["90 GB moved, 65.1% of traffic", "0 GB never left"]);
});

test("the pipe's title carries the true number behind a hairline", () => {
  assert.equal(
    pipeTitle(customers, ledger, true),
    "crm.public.customers: 0.32 GB moved, 0.2% of all bytes moved; 19.68 GB of 20 GB never left the source",
  );
  assert.equal(
    pipeTitle(returns, ledger, true),
    "exports.legacy.returns: 90 GB moved, 65.1% of all bytes moved; 0 GB of 90 GB never left the source",
  );
  assert.equal(pipeTitle(returns, ledger, false), "exports.legacy.returns: 90 GB at rest, not read yet");
});

test("the warehouse bar is empty on every step and labelled 4,910 GB", () => {
  for (const s of trace) {
    const g = ghostBar(s.copiedToWarehouseGb, ledger, 31);
    assert.equal(g.filled, 0);
    assert.equal(g.label, "0 of 4,910 GB copied");
  }
  assert.equal(ghostBar(2455, ledger, 31).filled, 15.5);
  assert.equal(ghostBar(9999, ledger, 31).filled, 31);
});

test("the join marks scale with the plan that ran", () => {
  const maxShuffledGb = Math.max(...plans.map((p) => p.shuffledGb));
  const maxBuildGbPerWorker = Math.max(...plans.map((p) => p.peakGbPerWorker));
  assert.equal(maxShuffledGb, 46.2);
  assert.equal(maxBuildGbPerWorker, 2.432);
  const marks = (id: string) => {
    const p = plans.find((x) => x.id === id)!;
    return { shuffledGb: p.shuffledGb, buildGbPerWorker: p.peakGbPerWorker, maxShuffledGb, maxBuildGbPerWorker };
  };
  const ran = plans.find((p) => p.ran)!;
  assert.equal(ran.id, "P1-partitioned-partitioned");
  const a = joinMarkSizes(marks(ran.id), 8, 0.3, 11);
  assert.equal(a.band, 8);
  near(a.build, (11 * 0.608) / 2.432);
  const b = joinMarkSizes(marks("P2-broadcast-partitioned"), 8, 0.3, 11);
  near(b.band, (8 * 1.8) / 46.2);
  near(b.build, (11 * 1.99) / 2.432);
  // Less on the wire, more in memory: the trade the two marks show.
  assert.ok(b.band < a.band && b.build > a.build);
  assert.equal(
    joinMarksText(marks(ran.id), workers),
    "The join moves 46.2 GB between the 4 workers, and each holds 0.61 GB of hash tables.",
  );
});
