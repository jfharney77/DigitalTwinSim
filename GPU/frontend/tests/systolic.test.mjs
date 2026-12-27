// DCI-360: the processing-element grid an MMA step opens into.
// Run from GPU/frontend:  node --test tests/systolic.test.mjs
// The beat formula is checked against a second implementation below: a grid of
// registers that really shifts A right and B down one cell a beat and
// multiplies whatever meets. It shares nothing with systolic.ts.
import assert from "node:assert/strict";
import { test } from "node:test";
import { loadModules, loadFixtures } from "./_load.mjs";

const S = await loadModules("rankSlice", "systolic");
const fixtures = loadFixtures();
const byId = (id) => fixtures.find((f) => f.id === id);
const pct = (x) => (100 * x).toFixed(1);

// --- the independent model: registers, not a formula -----------------------
// a[i][k], b[k][j]. Row i of A is fed into the left edge delayed i beats;
// column j of B into the top edge delayed j beats. Each beat every cell
// multiplies the pair it holds, adds it to its own sum, and hands A to the
// right and B down.
function march(a, b) {
  const R = a.length, K = a[0].length, C = b[0].length;
  const aReg = Array.from({ length: R }, () => Array(C).fill(null));
  const bReg = Array.from({ length: R }, () => Array(C).fill(null));
  const c = Array.from({ length: R }, () => Array(C).fill(0));
  const doneAt = Array.from({ length: R }, () => Array(C).fill(-1));
  const firstAt = Array.from({ length: R }, () => Array(C).fill(-1));
  let busyCellBeats = 0, beat = 0, lastBusy = -1;
  const ranks = []; // ranks[beat][i][j] = rank multiplied, or null
  for (; beat < K + R + C + 5; beat++) {
    for (let i = R - 1; i >= 0; i--)
      for (let j = C - 1; j >= 0; j--) {
        aReg[i][j] = j > 0 ? aReg[i][j - 1] : beat - i >= 0 && beat - i < K ? { k: beat - i, v: a[i][beat - i] } : null;
      }
    for (let j = C - 1; j >= 0; j--)
      for (let i = R - 1; i >= 0; i--) {
        bReg[i][j] = i > 0 ? bReg[i - 1][j] : beat - j >= 0 && beat - j < K ? { k: beat - j, v: b[beat - j][j] } : null;
      }
    const row = Array.from({ length: R }, () => Array(C).fill(null));
    for (let i = 0; i < R; i++)
      for (let j = 0; j < C; j++) {
        const x = aReg[i][j], y = bReg[i][j];
        if (!x && !y) continue;
        assert.ok(x && y && x.k === y.k, `beat ${beat} cell ${i},${j}: a pair out of step`);
        c[i][j] += x.v * y.v;
        row[i][j] = x.k;
        busyCellBeats++;
        lastBusy = beat;
        if (firstAt[i][j] < 0) firstAt[i][j] = beat;
        doneAt[i][j] = beat;
      }
    ranks.push(row);
  }
  return { c, beats: lastBusy + 1, busyCellBeats, doneAt, firstAt, ranks, R, C, K };
}
const operand = (rows, cols, f) =>
  Array.from({ length: rows }, (_, i) => Array.from({ length: cols }, (_, j) => f(i, j)));
const matmul = (a, b) =>
  a.map((row) => b[0].map((_, j) => row.reduce((s, v, k) => s + v * b[k][j], 0)));

const SHAPES = [[8, 8, 8], [16, 16, 16], [16, 16, 64], [8, 8, 64], [4, 8, 12], [16, 4, 8], [1, 1, 1], [3, 5, 2]];

for (const [R, C, K] of SHAPES) {
  test(`marching registers agree with the formula at R=${R} C=${C} K=${K}`, () => {
    const a = operand(R, K, (i, j) => ((i + j) % 9) + 1);
    const b = operand(K, C, (i, j) => ((i * 2 + j) % 9) + 1);
    const m = march(a, b);
    assert.deepEqual(m.c, matmul(a, b)); // the array really multiplies
    assert.equal(m.beats, S.beats(R, C, K));
    assert.equal(m.busyCellBeats, R * C * K);
    assert.equal(m.busyCellBeats / (R * C * m.beats), S.busy(R, C, K));
    for (let beat = 0; beat < m.ranks.length; beat++)
      for (let i = 0; i < R; i++)
        for (let j = 0; j < C; j++)
          assert.equal(S.cellAt(i, j, beat, K), m.ranks[beat][i][j], `beat ${beat} cell ${i},${j}`);
    // The far corner is the last to finish, on beat K + R + C - 3 from 0.
    assert.equal(m.doneAt[R - 1][C - 1], K + R + C - 3);
    assert.equal(Math.max(...m.doneAt.flat()), m.doneAt[R - 1][C - 1]);
    assert.equal(m.firstAt[0][0], 0);
    for (const e of [0, 1, R, K, m.beats])
      for (let i = 0; i < R; i++)
        for (let j = 0; j < C; j++) {
          let n = 0;
          for (let x = 0; x < e; x++) if (m.ranks[x][i][j] !== null) n++;
          assert.equal(S.accumulated(i, j, e, K), n);
        }
  });
}

test("the spec's table, computed", () => {
  assert.deepEqual([S.beats(8, 8, 8), pct(S.busy(8, 8, 8))], [22, "36.4"]);
  assert.deepEqual([S.beats(16, 16, 16), pct(S.busy(16, 16, 16))], [46, "34.8"]);
  assert.deepEqual([S.beats(16, 16, 64), pct(S.busy(16, 16, 64))], [94, "68.1"]);
  assert.deepEqual([S.beats(8, 8, 64), pct(S.busy(8, 8, 64))], [78, "82.1"]);
});

// What the panel would report for every MMA step of a fixture.
function windows(f) {
  const out = [];
  f.trace.forEach((s, c) => {
    const g = S.gridFor(s, f.tileSize, f.m, f.n, f.mmaM ?? 16, f.mmaN ?? 16);
    if (!g) return;
    out.push({ c, g, w: S.beatWindow(f.trace, c, g.rows, g.cols), streamed: S.streamed(f.trace, c) });
  });
  return out;
}

test("no grid on scalar traces or off MMA steps", () => {
  for (const f of fixtures) {
    f.trace.forEach((s, c) => {
      const g = S.gridFor(s, f.tileSize, f.m, f.n, f.mmaM ?? 16, f.mmaN ?? 16);
      assert.equal(g !== null, s.mma === true, `${f.id} cursor ${c}`);
      assert.equal(S.runAt(f.trace, c) !== null, s.mma === true);
    });
    if (f.execution !== "tensor") assert.equal(windows(f).length, 0);
  }
});

test("N = 8 and N = 16 whole matrix: one step, 22 and 46 beats", () => {
  const a = windows(byId("n8-tensor"));
  assert.equal(a.length, 1);
  assert.deepEqual([a[0].g.rows, a[0].g.cols, a[0].w.total, pct(a[0].w.busy)], [8, 8, 22, "36.4"]);
  const b = windows(byId("n16-tensor"));
  assert.equal(b.length, 1);
  assert.deepEqual([b[0].g.rows * b[0].g.cols, b[0].w.total, pct(b[0].w.busy)], [256, 46, "34.8"]);
  assert.deepEqual([b[0].w.from, b[0].w.to], [0, 46]);
});

test("N = 64 tile 16 serial: every step refills, 46 beats at 34.8%", () => {
  const w = windows(byId("n64-t16-tensor"));
  assert.equal(w.length, 64);
  assert.ok(w.every((x) => !x.streamed && x.w.total === 46 && pct(x.w.busy) === "34.8"));
  assert.ok(w.every((x) => x.w.from === 0 && x.w.to === 46));
});

test("N = 64 tile 16 double-buffered: four steps stream, 94 beats at 68.1%", () => {
  const f = byId("n64-t16-tensor-db");
  const w = windows(f);
  assert.equal(w.length, 64);
  assert.ok(w.every((x) => x.w.total === 94 && x.w.K === 64 && pct(x.w.busy) === "68.1"));
  assert.equal(w.filter((x) => x.streamed).length, 48); // 3 of every 4
  assert.deepEqual(w.slice(0, 4).map((x) => [x.w.from, x.w.to]), [[0, 16], [16, 32], [32, 48], [48, 94]]);
  assert.deepEqual(w.slice(0, 5).map((x) => x.streamed), [false, true, true, true, false]);
  const run = S.runAt(f.trace, w[2].c);
  assert.deepEqual([run.steps, run.k0, run.k1], [4, 0, 64]);
});

test("N = 64 tile 8 double-buffered: eight steps of 8 stream, 78 beats at 82.1%", () => {
  const w = windows(byId("n64-t8-tensor-db"));
  assert.equal(w.length, 512);
  assert.ok(w.every((x) => x.g.rows === 8 && x.g.cols === 8 && x.w.total === 78 && pct(x.w.busy) === "82.1"));
  assert.equal(S.runAt(byId("n64-t8-tensor-db").trace, w[0].c).steps, 8);
});

test("a serial trace also streams inside one k-tile deeper than mmaK", () => {
  // Tile 32 holds two 16-rank chunks per load, so the second follows the first.
  const w = windows(byId("n64-t32-tensor"));
  assert.deepEqual(w.slice(0, 4).map((x) => x.streamed), [false, true, false, true]);
  // The tile is 32 × 32: four 16 × 16 grids, the first one drawn.
  assert.deepEqual([w[0].g.rows, w[0].g.cols, w[0].g.grids, w[0].g.tileRows], [16, 16, 4, 32]);
  assert.deepEqual([w[0].w.K, w[0].w.total, pct(w[0].w.busy)], [32, 62, "51.6"]);
  const n32 = windows(byId("n32-tensor"));
  assert.deepEqual(n32.map((x) => [x.w.from, x.w.to, x.w.total]), [[0, 16, 62], [16, 62, 62]]);
});

test("ragged tiles give smaller grids and short chunks", () => {
  const w = windows(byId("n20-t8-tensor-ragged"));
  assert.ok(w.some((x) => x.g.rows === 4 && x.g.cols === 4));
  assert.ok(w.some((x) => x.g.rows === 8 && x.g.cols === 4));
  for (const x of w) assert.equal(x.w.total, x.w.K + x.g.rows + x.g.cols - 2);
});

test("a run's windows tile its beats with no gap and no overlap", () => {
  for (const f of fixtures.filter((x) => x.execution === "tensor")) {
    const w = windows(f);
    w.forEach((x, i) => {
      if (x.streamed) assert.equal(x.w.from, w[i - 1].w.to, `${f.id} cursor ${x.c}`);
      else assert.equal(x.w.from, 0);
      const next = w[i + 1];
      if (!next || !next.streamed) assert.equal(x.w.to, x.w.total);
      assert.ok(x.w.to > x.w.from);
    });
  }
});

test("beatAt maps the dwell fraction onto the step's own beats", () => {
  const w = { total: 94, from: 48, to: 94, K: 64, busy: 64 / 94 };
  assert.equal(S.beatAt(w, 0), 48);
  assert.equal(S.beatAt(w, 0.5), 71);
  assert.equal(S.beatAt(w, 1), 94);
  assert.equal(S.beatAt(w, 7), 94);
  assert.equal(S.beatAt(w, -1), 48);
});

test("cellAt at the corners of a 16 × 16 × 16 step", () => {
  assert.equal(S.cellAt(0, 0, 0, 16), 0);
  assert.equal(S.cellAt(0, 0, 15, 16), 15);
  assert.equal(S.cellAt(0, 0, 16, 16), null);
  assert.equal(S.cellAt(15, 15, 29, 16), null);
  assert.equal(S.cellAt(15, 15, 30, 16), 0);
  assert.equal(S.cellAt(15, 15, 45, 16), 15); // beat K + R + C - 3
  assert.equal(S.cellAt(15, 15, 46, 16), null);
  assert.equal(S.cellAt(0, 15, 14, 16), null);
  assert.equal(S.cellAt(0, 15, 15, 16), 0);
});
