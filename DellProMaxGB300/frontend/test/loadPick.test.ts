// DCI-279: which row the load panel shows and how it words the comparison.
// Run with `npm test` (node --test). The answer is saved from the backend
// and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { longestLine, pickCase, seconds, stageShares, tableRows } from "../src/loadPick.ts";

const data = JSON.parse(
  readFileSync(new URL("./fixtures/load.json", import.meta.url), "utf8"),
);

test("the default row is the trace's 240-second load", () => {
  const c = pickCase(data.cases, "mmap-faults", "one-drive", true);
  assert.equal(c.id, data.defaultId);
  assert.equal(seconds(c.loadSeconds), "240 s");
  assert.equal(
    longestLine(c),
    "Longest wait before the first token: the model load, 240 s. The boot is 90 s.",
  );
});

test("with a parallel reader the boot is the longest wait", () => {
  const one = pickCase(data.cases, "parallel-buffered", "one-drive", true);
  assert.equal(
    longestLine(one),
    "Longest wait before the first token: boot, 90 s. The model load is 42 s.",
  );
  const four = pickCase(data.cases, "parallel-direct", "four-striped", true);
  assert.equal(
    longestLine(four),
    "Longest wait before the first token: boot, 90 s. The model load is 11 s.",
  );
});

test("the stage bars are shares of the wait and sum to one", () => {
  for (const c of data.cases) {
    const shares = stageShares(c);
    assert.deepEqual(shares.map((s) => s.phase), ["power", "post", "boot", "map", "prefill"]);
    assert.ok(Math.abs(shares.reduce((n, s) => n + s.frac, 0) - 1) < 1e-9);
    assert.equal(shares.reduce((n, s) => n + s.seconds, 0), c.firstTokenSeconds);
  }
});

test("the table has a row for each loader on each layout", () => {
  const rows = tableRows(data);
  assert.equal(rows.length, 6);
  const misfits = rows.filter((r) => !r.keep.fits).map((r) => r.id);
  assert.deepEqual(misfits, ["parallel-buffered.one-drive", "parallel-buffered.four-striped"]);
  assert.ok(rows.every((r) => r.drop.fits));
});

test("an unknown choice finds no row", () => {
  assert.equal(pickCase(data.cases, "nope", "one-drive", true), undefined);
});
