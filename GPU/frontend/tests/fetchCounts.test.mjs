// DCI-014: per-element operand fetch counts replayed from a trace.
// Run from GPU/frontend:  node --test tests/fetchCounts.test.mjs
// (fetchCounts.ts is compiled on the fly with the TypeScript already installed;
// the Python mirror and the byte cross-check are in backend/tests/test_fetch_counts.py.)
import assert from "node:assert/strict";
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";
import { test } from "node:test";

const here = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const ts = require("typescript");
const src = readFileSync(join(here, "..", "src", "fetchCounts.ts"), "utf8");
const js = ts.transpileModule(src, {
  compilerOptions: { module: "ESNext", target: "ES2020" },
}).outputText;
const out = join(mkdtempSync(join(tmpdir(), "fetch-")), "fetchCounts.mjs");
writeFileSync(out, js);
const F = await import(pathToFileURL(out).href);

// A trace with the engine's shape: serial = load then k computes per pair;
// pipelined = one prologue load, then computes only (later loads overlap).
function trace(m, k, n, t, pipelined) {
  const sp = (d) => Math.ceil(d / t);
  const s = [{ phase: "idle", tileRow: null, tileCol: null, kTile: null }];
  let first = true;
  for (let r = 0; r < sp(m); r++)
    for (let c = 0; c < sp(n); c++) {
      for (let kt = 0; kt < sp(k); kt++) {
        if (!pipelined || first) s.push({ phase: "load", tileRow: r, tileCol: c, kTile: kt });
        first = false;
        const depth = Math.min(t, k - kt * t);
        for (let x = 0; x < depth; x++) s.push({ phase: "compute", tileRow: r, tileCol: c, kTile: kt });
      }
      s.push({ phase: "writeback", tileRow: r, tileCol: c, kTile: null });
    }
  s.push({ phase: "done", tileRow: null, tileCol: null, kTile: null });
  return s;
}
const all = (grid) => new Set(grid.flat());

test("one tile: every element once at done", () => {
  const tr = trace(8, 8, 8, 8, false);
  const f = F.fetchCounts(tr, tr.length - 1, 8, 8, 8, 8);
  assert.deepEqual([...all(f.a)], [1]);
  assert.deepEqual([...all(f.b)], [1]);
});

test("T dividing N: every element N/T times", () => {
  const tr = trace(8, 8, 8, 2, false);
  const f = F.fetchCounts(tr, tr.length - 1, 8, 8, 8, 2);
  assert.deepEqual([...all(f.a)], [4]);
  assert.deepEqual([...all(f.b)], [4]);
  assert.equal(f.max, 4);
});

test("ragged rectangular: A ceil(N/T), B ceil(M/T), matching expectedFetches", () => {
  const [m, k, n, t] = [5, 7, 6, 3];
  const tr = trace(m, k, n, t, false);
  const f = F.fetchCounts(tr, tr.length - 1, m, k, n, t);
  const e = F.expectedFetches(m, n, t);
  assert.deepEqual([...all(f.a)], [e.a]);
  assert.deepEqual([...all(f.b)], [e.b]);
  assert.deepEqual([e.a, e.b, e.aNoReuse, e.bNoReuse], [2, 2, 6, 5]);
});

test("double buffering: same totals at done", () => {
  for (const [m, k, n, t] of [[8, 8, 8, 2], [7, 7, 7, 3], [5, 7, 6, 3]]) {
    const a = trace(m, k, n, t, false), b = trace(m, k, n, t, true);
    const fa = F.fetchCounts(a, a.length - 1, m, k, n, t);
    const fb = F.fetchCounts(b, b.length - 1, m, k, n, t);
    assert.deepEqual(fa.a, fb.a);
    assert.deepEqual(fa.b, fb.b);
  }
});

test("counts never decrease as the cursor advances, and start at zero", () => {
  const tr = trace(6, 6, 6, 2, true);
  let prev = null;
  for (let c = 0; c < tr.length; c++) {
    const f = F.fetchCounts(tr, c, 6, 6, 6, 2);
    const flat = [...f.a.flat(), ...f.b.flat()];
    if (prev) flat.forEach((x, i) => assert.ok(x >= prev[i]));
    else assert.ok(flat.every((x) => x === 0));
    prev = flat;
  }
});
