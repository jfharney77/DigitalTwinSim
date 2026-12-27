// DCI-390: the C grid's replay equals the engine's MAC count at every cursor.
// Run from GPU/frontend:  node --test tests/cellDepths.test.mjs
// The traces are the engine's own (tests/fixtures/traces.json, written by
// backend/scripts/dump_fixture_traces.py and kept fresh by
// backend/tests/test_fixture_traces.py).
import assert from "node:assert/strict";
import { test } from "node:test";
import { loadModules, loadFixtures } from "./_load.mjs";

const D = await loadModules("cellDepths");
const fixtures = loadFixtures();
const sum = (grid) => grid.flat().reduce((a, b) => a + b, 0);

// The first cursor where the replayed depths and macDone disagree, or null.
function firstMismatch(f, trace = f.trace) {
  for (let c = 0; c < trace.length; c++) {
    const got = sum(D.cellDepths(trace, c, f.m, f.n, f.k, f.tileSize));
    if (got !== trace[c].macDone)
      return `${f.id}: cursor ${c} (${trace[c].phase}): depth sum ${got}, macDone ${trace[c].macDone}`;
  }
  return null;
}

test("the fixture covers every schedule the replay has to follow", () => {
  assert.ok(fixtures.length >= 6);
  assert.ok(fixtures.some((f) => f.doubleBuffer));
  assert.ok(fixtures.some((f) => f.execution === "tensor"));
  assert.ok(fixtures.some((f) => f.m !== f.n || f.k !== f.n));
  assert.ok(fixtures.some((f) => f.n % f.tileSize !== 0));
  assert.ok(fixtures.some((f) => f.trace.some((s) => (s.ranksPerStep ?? 1) > 1)));
});

for (const f of fixtures) {
  test(`${f.id}: depth sum equals macDone at every cursor`, () => {
    const bad = firstMismatch(f);
    assert.equal(bad, null, bad ?? "");
  });

  test(`${f.id}: every cell is K deep at the last state`, () => {
    const last = D.cellDepths(f.trace, f.trace.length - 1, f.m, f.n, f.k, f.tileSize);
    assert.deepEqual([...new Set(last.flat())], [f.k]);
    assert.equal(f.trace[f.trace.length - 1].macDone, f.m * f.k * f.n);
    assert.equal(f.macTotal, f.m * f.k * f.n);
  });
}

test("one compute state's k changed by hand is caught, with the cursor and both sums", () => {
  for (const f of fixtures) {
    const at = f.trace.findIndex((s) => s.phase === "compute");
    // The replay caps a depth at K, so a state already at K is bent down.
    const to = f.trace[at].k < f.k ? f.trace[at].k + 1 : f.trace[at].k - 1;
    const bent = f.trace.map((s, i) => (i === at ? { ...s, k: to } : s));
    const bad = firstMismatch(f, bent);
    assert.ok(bad, `${f.id}: a bent k went unnoticed`);
    assert.match(bad, new RegExp(`cursor ${at} \\(compute\\): depth sum \\d+, macDone \\d+`));
  }
});

test("a cursor past the end reads as the last state; a negative one as nothing", () => {
  const f = fixtures[1];
  const end = D.cellDepths(f.trace, f.trace.length + 5, f.m, f.n, f.k, f.tileSize);
  assert.equal(sum(end), f.m * f.k * f.n);
  assert.equal(sum(D.cellDepths(f.trace, -1, f.m, f.n, f.k, f.tileSize)), 0);
});
