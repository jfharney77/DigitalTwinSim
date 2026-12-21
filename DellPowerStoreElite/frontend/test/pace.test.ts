// DCI-314: the pace panel's row picking and wording. Run with `npm test`.
// The rows are saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { clampShare, fmtHours, fmtRate, rowFor, timesTheWindow } from "../src/pace.ts";
import type { PaceLike } from "../src/pace.ts";

const P = JSON.parse(
  readFileSync(new URL("./fixtures/pace.json", import.meta.url), "utf8"),
) as PaceLike & { floorPct: number; baseIopsThousands: number };

test("the slider stops at the floor's cap", () => {
  assert.equal(P.capPct, 100 - P.floorPct);
  assert.equal(clampShare(P, 40), 15);
  assert.equal(clampShare(P, 0), 1);
  assert.equal(clampShare(P, 7.6), 8);
  assert.equal(rowFor(P, 99)!.copySharePct, 15);
});

test("at the cap hosts sit exactly on the floor", () => {
  const r = rowFor(P, P.capPct)!;
  assert.equal(r.hostSharePct, P.floorPct);
  assert.equal(r.hostIopsThousands, (P.baseIopsThousands * P.floorPct) / 100);
  assert.equal(r.copyRateMbPerS, 1875);
  assert.equal(r.reducedHours, 35.6);
  assert.equal(r.unreducedHours, 177.8);
});

test("a gentler copy keeps hosts faster and takes longer", () => {
  for (let i = 1; i < P.rows.length; i++) {
    assert.ok(P.rows[i].hostIopsThousands < P.rows[i - 1].hostIopsThousands);
    assert.ok(P.rows[i].reducedHours < P.rows[i - 1].reducedHours);
  }
});

test("no share inside the cap fits the trace's window", () => {
  for (const r of P.rows) assert.ok(timesTheWindow(P, r.reducedHours) > 6, `${r.copySharePct}%`);
  assert.equal(Math.round(timesTheWindow(P, rowFor(P, 15)!.reducedHours) * 10) / 10, 6.1);
});

test("wording", () => {
  assert.equal(fmtHours(35.6), "35.6 hours");
  assert.equal(fmtHours(177.8), "7.4 days (177.8 hours)");
  assert.equal(fmtRate(250), "250 MB/s");
  assert.equal(fmtRate(1875), "1.88 GB/s");
});
