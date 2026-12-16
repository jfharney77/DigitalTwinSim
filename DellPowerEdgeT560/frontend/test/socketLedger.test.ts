// DCI-251. The trace is saved from the engine (backend/tests/test_socket_ledger.py).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  BREAKER_AMPS,
  CONTINUOUS_AMPS,
  MAX_CORD_WATTS,
  MAX_CORD_WIDTH,
  cordWatts,
  cordWidth,
  cordWidths,
  ledgerText,
  movedWatts,
  socketGauge,
  supplyShare,
} from "../src/socketLedger.ts";

const trace = JSON.parse(
  readFileSync(new URL("./fixtures/ledger.json", import.meta.url), "utf8"),
);
const at = (phase: string) => trace.findIndex((s: { phase: string }) => s.phase === phase);

test("width rises with watts, is nothing at zero, and stops at the circuit's limit", () => {
  assert.equal(cordWidth(0), 0);
  for (let w = 1; w <= MAX_CORD_WATTS; w += 7) assert.ok(cordWidth(w) > cordWidth(w - 1));
  assert.equal(cordWidth(MAX_CORD_WATTS), MAX_CORD_WIDTH);
  assert.equal(cordWidth(MAX_CORD_WATTS * 2), MAX_CORD_WIDTH);
});

test("the two cords carry the wall's watts on every step", () => {
  for (const s of trace) {
    const [a, b] = cordWatts(s);
    assert.equal(a + b, s.wallWatts);
  }
});

test("the gauge stays under the continuous limit and its headroom closes", () => {
  for (const s of trace) {
    const g = socketGauge(s);
    assert.ok(g.amps <= g.continuous && g.continuous < g.breaker);
    assert.ok(Math.abs(g.amps + g.headroom - CONTINUOUS_AMPS) < 0.011);
    assert.equal(g.fill, s.wallAmps / BREAKER_AMPS);
  }
});

test("the cord pull empties cord A, moves its watts and leaves the gauge still", () => {
  const i = at("cordpull");
  const [s, before] = [trace[i], trace[i - 1]];
  assert.equal(cordWidths(s)[0], 0);
  assert.equal(s.supplyBWatts, s.wallWatts);
  assert.deepEqual(movedWatts(s, before), { from: 0, watts: before.supplyAWatts });
  assert.equal(s.supplyBWatts - before.supplyBWatts, before.supplyAWatts);
  assert.equal(socketGauge(s).fill, socketGauge(before).fill);
  assert.match(ledgerText(s, before), /Cord A 0 W.*moved to the other cord/);
});

test("nothing is said to move on any other step", () => {
  trace.forEach((s: never, i: number) => {
    if (i !== at("cordpull")) assert.equal(movedWatts(s, trace[i - 1] ?? null), null);
  });
});

test("the share is of the rating and never passes one", () => {
  assert.equal(supplyShare(165), 0.275);
  assert.equal(supplyShare(0), 0);
  assert.equal(supplyShare(900), 1);
});
