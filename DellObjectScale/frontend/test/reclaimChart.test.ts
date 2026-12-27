// TI-130: the reclaim card's cells and words. Run with `npm test`. The table
// is saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { cells, chunkCaption, fractions, rowFor, statLines } from "../src/reclaimChart.ts";
import type { ReclaimResponse } from "../src/types.ts";

const data = (JSON.parse(
  readFileSync(new URL("./fixtures/trace.json", import.meta.url), "utf8"),
) as { reclaim: ReclaimResponse }).reclaim;
const dead = (c: boolean[]) => c.filter(Boolean).length;

test("every fraction, pattern and threshold has a row", () => {
  for (const f of fractions(data))
    for (const t of data.thresholds)
      for (const p of ["random", "oldest-first"])
        assert.ok(rowFor(data, f, p, t.value), `${f} ${p} ${t.value}`);
});

test("a quarter at random leaves 8 of 32 cells dead; oldest first all 32", () => {
  const rand = rowFor(data, 0.25, "random", 0.5)!;
  const aged = rowFor(data, 0.25, "oldest-first", 0.5)!;
  assert.equal(cells(rand, 32).length, 32);
  assert.equal(dead(cells(rand, 32)), 8);
  assert.equal(dead(cells(aged, 32)), 32);
  assert.match(chunkCaption(rand, 32), /8 of 32 objects dead, merged from 16/);
  assert.equal(dead(cells(rowFor(data, 0, "oldest-first", 0.5)!, 32)), 0);
});

test("the figures are the backend's", () => {
  const line = (p: string) =>
    Object.fromEntries(statLines(rowFor(data, 0.25, p, 0.5)!).map((s) => [s.label, s.value]));
  assert.equal(line("random")["raw freed"], "0.66 TB");
  assert.equal(line("oldest-first")["raw freed"], "160 TB");
  assert.equal(line("oldest-first")["copied by reclamation"], "0 TB");
  assert.equal(line("oldest-first")["copy time before it all returns"], "none");
});
