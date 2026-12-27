// DCI-388: the C grid's rounded values are a lookup into the backend's
// partial sums at the depth cellDepths gives. This checks the lookup against
// the replay's own per-state counts, on fixtures the backend wrote
// (tests/fixtures/numerics.json, backend/scripts/dump_numerics_fixture.py,
// kept fresh by backend/tests/test_numerics.py).
// Run from GPU/frontend:  node --test tests/numerics.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "node:test";
import { loadModules } from "./_load.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const doc = JSON.parse(readFileSync(join(here, "fixtures", "numerics.json"), "utf8"));
const fixtures = doc.fixtures.map((f) => ({
  ...f,
  trace: f.states.map((row) => Object.fromEntries(doc.columns.map((c, i) => [c, row[i]]))),
}));
const D = await loadModules("cellDepths");
const N = await loadModules("numerics");
const byId = Object.fromEntries(fixtures.map((f) => [f.id, f]));

test("the fixture covers both orders, both paths and an exact case", () => {
  assert.ok(fixtures.some((f) => f.chunkSum && f.chunkEnds.length < f.k));
  assert.ok(fixtures.some((f) => !f.chunkSum && f.chunkEnds.length === f.k));
  assert.ok(fixtures.some((f) => f.wrongCellsFinal === 0));
  assert.ok(fixtures.some((f) => f.m !== f.n || f.k !== f.n));
});

for (const f of fixtures) {
  test(`${f.id}: wrong cells at every cursor equal the replay's count`, () => {
    for (let c = 0; c < f.trace.length; c++) {
      const depth = D.cellDepths(f.trace, c, f.m, f.n, f.k, f.tileSize);
      assert.equal(N.wrongAt(f, f.a, f.b, depth), f.wrongCells[c], `${f.id} cursor ${c}`);
    }
    assert.equal(f.wrongCells[f.trace.length - 1], f.wrongCellsFinal);
  });

  test(`${f.id}: every depth the grid can show has a partial sum`, () => {
    for (let c = 0; c < f.trace.length; c++) {
      const depth = D.cellDepths(f.trace, c, f.m, f.n, f.k, f.tileSize);
      for (let i = 0; i < f.m; i++)
        for (let j = 0; j < f.n; j++)
          assert.notEqual(N.roundedAt(f, i, j, depth[i][j]), null, `${f.id} C[${i}][${j}] cursor ${c}`);
    }
  });
}

test("the pinned twin figures: N = 16, bf16", () => {
  const f = byId["n16-t4-bf16"];
  assert.equal(f.wrongCellsFinal, 210);
  assert.deepEqual(f.worstCell, [2, 5]);
  assert.equal(N.exactAt(f.a, f.b, 2, 5, 16), 500);
  assert.equal(N.roundedAt(f, 2, 5, 16), 496);
  const path = N.cellPath(f, f.a, f.b, 2, 5);
  assert.equal(path.length, 17);
  assert.deepEqual(path[0], { k: 0, exact: 0, rounded: 0 });
  assert.deepEqual(path[16], { k: 16, exact: 500, rounded: 496 });
  // exact while the sum is under 256, the last integer bf16 always holds
  const first = N.firstWrongDepth(path);
  assert.ok(first !== null && path.find((p) => p.k === first).exact > 256);
  for (const p of path) if (p.exact <= 256) assert.equal(p.rounded, p.exact);
});

test("an fp16 accumulator is exact on these operands", () => {
  const f = byId["n16-fp16-exact"];
  assert.equal(N.firstWrongDepth(N.cellPath(f, f.a, f.b, 2, 5)), null);
});

test("a chunked run stops only at step ends", () => {
  const f = byId["n32-t8-tensor-chunk"];
  assert.deepEqual(f.chunkEnds, [8, 16, 24, 32]);
  assert.equal(N.roundedAt(f, 0, 0, 5), null);
  assert.equal(N.roundedAt(f, 0, 0, 0), 0);
  assert.equal(N.cellPath(f, f.a, f.b, 0, 0).length, 5);
});

test("formatting", () => {
  assert.equal(N.pct(0), "0%");
  assert.equal(N.pct(0.0129496), "1.29%");
  assert.equal(N.pct(0.00034), "0.0340%");
  assert.equal(N.pct(8.03e-7), "0.000080%");
  assert.equal(N.pct(2.3e-9), "under 0.000001%");
  assert.equal(N.pct(2.55), "255%");
  assert.equal(N.pctShort(0.7503), "75.0%");
  assert.equal(N.pctShort(0.0703), "7.03%");
  assert.equal(N.pctShort(0.000754), "0.075%");
  assert.match(N.pct(null), /^none/);
  assert.equal(N.num(1791), "1,791");
  assert.equal(N.num(Infinity), "overflow");
  assert.equal(N.cellNote(1791, 1840, "bf16"), "exact 1,791, bf16 accumulator gives 1,840");
  assert.match(N.orderLabel("chunked", 16), /16 ranks summed in fp32/);
  assert.equal(N.orderLabel("running", 1), "one addition a rank");
});
