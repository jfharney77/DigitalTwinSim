// DCI-304: the "returns as" switch and the payback lines, on the backend's own
// answer. The fixture is saved from the engine and kept current by
// backend/tests/test_rewrite.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { ICEBERG_HASH, modeFromHash, netSavedS, ordinal, paybackLine, pickView, rewriteLine, savingLine } from "../src/rewriteView.ts";
import { pipeWidths, scannedSources, sourceLines, trafficShare } from "../src/bytesMarks.ts";

const fx = JSON.parse(readFileSync(new URL("./fixtures/rewrite.json", import.meta.url), "utf8"));
const base = JSON.parse(readFileSync(new URL("./fixtures/bytes.json", import.meta.url), "utf8"));
const cost = fx.rewrite;

test("only #returns=iceberg opens the rewritten trace", () => {
  assert.equal(modeFromHash(ICEBERG_HASH), "iceberg");
  for (const h of ["", "#", "#joins", "#step=6", "#returns=csv", "#returns=iceberg2"]) {
    assert.equal(modeFromHash(h), "csv", h);
  }
});

test("the default answer stays on screen until the other has arrived", () => {
  assert.equal(pickView("csv", "base", "other"), "base");
  assert.equal(pickView("iceberg", "base", null), "base");
  assert.equal(pickView("iceberg", "base", "other"), "other");
});

test("the lines the counters print", () => {
  assert.equal(rewriteLine(cost), "reads 90 GB, writes 18 GB, 52 s");
  assert.equal(savingLine(cost), "89.52 GB and 42.9 s");
  assert.equal(paybackLine(cost), "1.21 queries: during the second run");
  assert.equal(ordinal(7), "7th");
});

test("the rewrite is behind after one query and ahead after two", () => {
  assert.equal(netSavedS(cost, 0), -52);
  assert.equal(netSavedS(cost, 1), -9.084);
  assert.equal(netSavedS(cost, 2), 33.832);
  assert.ok(netSavedS(cost, cost.paysBackOnRun - 1) < 0 && netSavedS(cost, cost.paysBackOnRun) > 0);
});

test("both traces have the same steps and phases, so the cursor holds", () => {
  assert.equal(fx.trace.length, base.trace.length);
  assert.deepEqual(fx.trace.map((s: { phase: string }) => s.phase), base.trace.map((s: { phase: string }) => s.phase));
});

test("the map's marks work on the rewritten ledger unchanged", () => {
  const seen = fx.trace.map((s: never) => [...scannedSources(s, fx.ledger)].join(","));
  assert.equal(seen[5], "orders,customers");
  assert.equal(seen[6], "orders,customers,returns");
  const returns = fx.ledger[2];
  assert.equal(returns.regionId, "src-returns");
  assert.deepEqual(sourceLines(returns, fx.ledger, true), ["0.48 GB moved, 1.0% of traffic", "17.52 GB never left"]);
  assert.ok(Math.abs(trafficShare(fx.ledger[0], fx.ledger) - 98.36) < 0.01);
  // The widest pipe is now the orders; the returns are drawn at the hairline.
  const w = pipeWidths(fx.ledger, new Set(["orders", "customers", "returns"]), 5, 0.6);
  assert.equal(w.orders, 5);
  assert.equal(w.returns, 0.6);
});

test("every region the rewritten trace lights is on the rewritten map", () => {
  const ids = new Set(fx.regionIds);
  for (const s of fx.trace) for (const id of s.activeRegions) assert.ok(ids.has(id), id);
  assert.ok(!ids.has("src-files"));
});
