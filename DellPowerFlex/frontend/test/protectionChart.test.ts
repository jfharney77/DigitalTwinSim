// DCI-114: the compare strip's words and bars. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import { bars, failuresText, headline, minutes, odds } from "../src/protectionChart.ts";
import type { ProtectionRow } from "../src/types.ts";

const row = (scheme: string, usable: number, mins: number, f: number, p: number): ProtectionRow => ({
  scheme, label: scheme, nodes: 11, legal: true, refusal: "", usablePercent: usable,
  sparePercent: usable / 11, rebuildReadTb: 30, rebuildMinutes: mins, failuresToLoss: f,
  lossProbability: p,
});
// The backend's numbers at 11 nodes (backend/tests/test_protection.py pins them).
const ROWS = [row("mirror", 50, 20, 1, 7.69e-6), row("ec22", 50, 40, 2, 2.13e-10), row("ec82", 80, 160, 2, 3.4e-9)];

test("the slowest legal rebuild fills its bar", () => {
  assert.equal(bars(ROWS[2], ROWS).rebuild, 1);
  assert.equal(bars(ROWS[0], ROWS).rebuild, 20 / 160);
  assert.equal(bars(ROWS[2], ROWS).usable, 0.8);
  assert.ok(bars(ROWS[2], ROWS).spare < bars(ROWS[2], ROWS).usable);
});

test("words", () => {
  assert.equal(minutes(20), "20 min");
  assert.equal(minutes(160), "2.7 h (160 min)");
  assert.equal(odds(7.69e-6), "1 in 130,000");
  assert.equal(failuresText(1), "1 more node failure");
  assert.match(headline(ROWS), /80% usable against 50%, rebuilds 8 times slower, and is still about 2,262 times less likely/);
  assert.match(headline([ROWS[0], ROWS[1], { ...ROWS[2], legal: false }]), /not legal/);
});
