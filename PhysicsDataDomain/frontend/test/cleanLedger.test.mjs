// DCI-294: the pure ledger-drawing helper, on engine output.
// cleanFixtures.json holds what backend/app/main.py's run_cleaning returned
// on 2026-12-19: the whole "Tuesday's clean" ledger (61 days) and twelve
// days of "The lock outlived the catalog", each with the trace's physicalTb.
// The same figures are pinned in backend/tests/test_cleaning.py.
// Run: npm test (Node 22.6+ strips the TypeScript types).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  BUCKETS, bucketTb, describeDay, ledgerTotal, px, py, stackAreas, zoomRange,
} from "../src/cleanLedger.ts";

const fx = JSON.parse(readFileSync(new URL("./cleanFixtures.json", import.meta.url), "utf8"));

test("the four buckets add up to the trace's physical TB on every fixture day", () => {
  for (const set of [fx.weekly, fx.lock]) {
    set.ledger.forEach((row, i) => {
      assert.ok(Math.abs(ledgerTotal(row) - set.physical[i]) < 8e-4, `day ${row.day}`);
      const sum = BUCKETS.reduce((t, b) => t + bucketTb(row, b), 0);
      assert.equal(sum, ledgerTotal(row));
    });
  }
});

test("weekly clean: the zoom axis brackets 6.13 to 6.42 TB and little else", () => {
  const [lo, hi] = zoomRange(fx.weekly.ledger, 31);
  assert.ok(lo < 6.133 && lo > 6.0, `${lo}`);
  assert.ok(hi > 6.418 && hi < 6.5, `${hi}`);
  // The swing is most of the strip.
  assert.ok((6.418 - 6.133) / (hi - lo) > 0.7);
});

test("zoomRange falls back to the whole run when nothing has settled", () => {
  const [lo, hi] = zoomRange(fx.weekly.ledger.slice(0, 5), 31);
  assert.ok(lo >= 0 && hi > 4.7);
  assert.deepEqual(zoomRange([], 31), [0, 1]);
});

test("stackAreas draws only the buckets that ever hold something", () => {
  const f = { w: 560, h: 150, pad: 4, days: 60, yMin: 0, yMax: 7 };
  const a = stackAreas(fx.weekly.ledger, f);
  assert.ok(a.live.startsWith("M") && a.live.endsWith("Z"));
  assert.ok(a.reclaimable.startsWith("M"));
  assert.equal(a.held, "");
  assert.equal(a.orphaned, "");
  const lock = stackAreas(fx.lock.ledger, { ...f, days: 730, yMax: 42 });
  assert.ok(lock.held && lock.orphaned && lock.live);
  assert.deepEqual(stackAreas(fx.weekly.ledger.slice(0, 1), f), {
    live: "", reclaimable: "", held: "", orphaned: "",
  });
});

test("the stack's top edge is the total, inside the frame", () => {
  const f = { w: 560, h: 150, pad: 4, days: 60, yMin: 0, yMax: 7 };
  const row = fx.weekly.ledger[43];
  assert.equal(row.reclaimableTb > 0.28, true);
  const top = py(f, ledgerTotal(row));
  assert.ok(top > f.pad && top < f.h - f.pad);
  assert.ok(stackAreas(fx.weekly.ledger, f).reclaimable.includes(`${px(f, 43).toFixed(1)},${top.toFixed(1)}`));
  // Values outside the axis are clamped to it, never drawn off the chart.
  assert.equal(py(f, 100), f.pad);
  assert.equal(py(f, -5), f.h - f.pad);
});

test("describeDay says what the catalog and the appliance each hold", () => {
  const alert = fx.lock.ledger.find((r) => r.day === 659);
  const text = describeDay(alert);
  assert.match(text, /^Day 659:/);
  assert.match(text, /lock ended and never deleted 29\.\d\d TB/);
  assert.match(text, /catalog lists 30 backups and the appliance holds 659/);
  const clean = fx.lock.ledger.find((r) => r.day === 667);
  assert.match(describeDay(clean), /The clean ran today/);
  assert.match(describeDay(fx.weekly.ledger[43]), /next clean is in 1 day\./);
});
