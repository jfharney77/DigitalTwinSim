// DCI-386: the slice each compute step consumes, checked on the engine's own
// traces (tests/fixtures/traces.json, DCI-390).
// Run from GPU/frontend:  node --test tests/rankSlice.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";
import { loadModules, loadFixtures } from "./_load.mjs";

const R = await loadModules("rankSlice");
const fixtures = loadFixtures();
const byId = (id) => fixtures.find((f) => f.id === id);
const slices = (f) => f.trace.map((s) => R.rankSlice(s, f.tileSize, f.m, f.n));

for (const f of fixtures) {
  test(`${f.id}: a slice on every compute state and nowhere else`, () => {
    const sl = slices(f);
    f.trace.forEach((s, c) => {
      assert.equal(sl[c] !== null, s.phase === "compute", `cursor ${c} (${s.phase})`);
    });
  });

  test(`${f.id}: slice MACs equal the step's macDone increment`, () => {
    const sl = slices(f);
    f.trace.forEach((s, c) => {
      if (!sl[c]) return;
      assert.equal(sl[c].macs, s.macDone - f.trace[c - 1].macDone, `cursor ${c}`);
    });
  });

  test(`${f.id}: the slice stays inside the active tiles`, () => {
    const sl = slices(f);
    f.trace.forEach((s, c) => {
      const x = sl[c];
      if (!x) return;
      const t = f.tileSize;
      assert.ok(x.k0 >= s.kTile * t && x.k1 <= Math.min(s.kTile * t + t, f.k), `k, cursor ${c}`);
      assert.ok(x.rows[0] === s.tileRow * t && x.rows[1] <= f.m, `rows, cursor ${c}`);
      assert.ok(x.cols[0] === s.tileCol * t && x.cols[1] <= f.n, `cols, cursor ${c}`);
      assert.equal(x.ranks, s.ranksPerStep ?? 1);
      assert.equal(x.k1, s.k);
    });
  });

  test(`${f.id}: each tile's slices cover 0..K once, in order`, () => {
    const seen = new Map();
    slices(f).forEach((x, c) => {
      if (!x) return;
      const key = `${f.trace[c].tileRow},${f.trace[c].tileCol}`;
      assert.equal(x.k0, seen.get(key) ?? 0, `cursor ${c}`);
      seen.set(key, x.k1);
    });
    for (const [key, k] of seen) assert.equal(k, f.k, `tile ${key}`);
  });
}

test("scalar steps are one rank wide: k0 runs 0..K-1 on a whole-matrix trace", () => {
  const f = byId("n8-whole");
  const sl = slices(f).filter(Boolean);
  assert.deepEqual(sl.map((x) => x.k0), [0, 1, 2, 3, 4, 5, 6, 7]);
  assert.ok(sl.every((x) => x.ranks === 1 && x.macs === 64));
  assert.deepEqual(sl.map(R.sliceTag), ["k 1", "k 2", "k 3", "k 4", "k 5", "k 6", "k 7", "k 8"]);
});

test("a 16-rank tensor step is one slice 0..16", () => {
  const f = byId("n16-tensor");
  const sl = slices(f).filter(Boolean);
  assert.equal(sl.length, 1);
  assert.deepEqual([sl[0].k0, sl[0].k1, sl[0].ranks, sl[0].macs], [0, 16, 16, 4096]);
  assert.equal(R.sliceTag(sl[0]), "k 1–16");
  const g = slices(byId("n64-t16-tensor")).filter(Boolean);
  assert.equal(R.sliceTag(g[2]), "k 33–48");
});

test("the tensor path takes mmaK times fewer steps where the tile allows", () => {
  const steps = (id) => slices(byId(id)).filter(Boolean).length;
  assert.equal(steps("n8-whole"), 8);
  assert.equal(steps("n8-tensor"), 1);
  assert.equal(steps("n32-tensor"), 2);
});

test("ragged edges clip the spans and a short last chunk", () => {
  const f = byId("n20-t8-tensor-ragged");
  const sl = slices(f).filter(Boolean);
  assert.deepEqual(sl.slice(0, 3).map((x) => x.ranks), [8, 8, 4]);
  assert.ok(sl.some((x) => x.rows[1] - x.rows[0] === 4 && x.cols[1] - x.cols[0] === 4));
  assert.equal(sl.reduce((a, x) => a + x.macs, 0), 20 * 20 * 20);
});

test("rectangular: A's slice is in K, the spans in M and N", () => {
  const f = byId("m8-k16-n4-t4");
  const last = slices(f).filter(Boolean).pop();
  assert.deepEqual([last.k0, last.k1], [15, 16]);
  assert.deepEqual(last.rows, [4, 8]);
  assert.deepEqual(last.cols, [0, 4]);
});

test("states that are not a drawable compute step give null", () => {
  const base = { phase: "compute", k: 3, tileRow: 0, tileCol: 0, kTile: 0, ranksPerStep: null };
  assert.ok(R.rankSlice(base, 4, 8, 8));
  assert.equal(R.rankSlice(null, 4, 8, 8), null);
  for (const phase of ["idle", "load", "writeback", "done", "exchange", "upload"])
    assert.equal(R.rankSlice({ ...base, phase }, 4, 8, 8), null, phase);
  assert.equal(R.rankSlice({ ...base, kTile: null }, 4, 8, 8), null);
  assert.equal(R.rankSlice({ ...base, k: 6 }, 4, 8, 8), null); // outside k-tile 0
  assert.equal(R.rankSlice({ ...base, k: 0 }, 4, 8, 8), null);
  assert.equal(R.rankSlice({ ...base, tileRow: 2 }, 4, 8, 8), null); // off the matrix
});

test("membership and bracket edges", () => {
  const sl = R.rankSlice(
    { phase: "compute", k: 6, tileRow: 1, tileCol: 0, kTile: 1, ranksPerStep: null }, 4, 8, 8);
  assert.deepEqual([sl.k0, sl.k1], [5, 6]);
  assert.ok(R.inSliceA(sl, 4, 5) && R.inSliceA(sl, 7, 5));
  assert.ok(!R.inSliceA(sl, 3, 5) && !R.inSliceA(sl, 4, 4) && !R.inSliceA(sl, 4, 6));
  assert.ok(R.inSliceB(sl, 5, 0) && R.inSliceB(sl, 5, 3));
  assert.ok(!R.inSliceB(sl, 5, 4) && !R.inSliceB(sl, 4, 0));
  assert.equal(R.sliceMarks([4, 8], [5, 6], 4, 5), "slice slice-n slice-w slice-e");
  assert.equal(R.sliceMarks([4, 8], [5, 6], 7, 5), "slice slice-s slice-w slice-e");
  assert.equal(R.sliceMarks([4, 8], [5, 6], 5, 5), "slice slice-w slice-e");
  assert.equal(R.sliceMarks([4, 8], [5, 6], 3, 5), "");
});
