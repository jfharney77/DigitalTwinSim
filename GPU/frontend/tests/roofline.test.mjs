// DCI-016: the roofline chart's geometry is a pure function of the response.
// Run from GPU/frontend:  node --test tests/roofline.test.mjs
// (roofline.ts is compiled on the fly with the TypeScript already installed.)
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
const src = readFileSync(join(here, "..", "src", "roofline.ts"), "utf8");
const js = ts.transpileModule(src, {
  compilerOptions: { module: "ESNext", target: "ES2020" },
}).outputText;
const out = join(mkdtempSync(join(tmpdir(), "roofline-")), "roofline.mjs");
writeFileSync(out, js);
const R = await import(pathToFileURL(out).href);

// Generic-128 at N=8 fp32: 4 MACs and 8 bytes per cycle, ridge 0.5, and the
// sweep I = N / (2 b ceil(N/T)) the backend test pins.
const points = [1, 2, 3, 4, 5, 6, 7, 8].map((t) => {
  const i = 8 / (2 * 4 * Math.ceil(8 / t));
  return { tileSize: t, arithmeticIntensity: i, attainableMacsPerCycle: Math.min(4, 8 * i) };
});
const base = (tile, ridge = 0.5) => ({
  intensity: points[tile - 1].arithmeticIntensity,
  ridge,
  bytesPerCycle: 8,
  scalarMacsPerCycle: 4,
  maxMultiplier: 8,
  tilePoints: points,
});
const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} != ${b}`);

test("the frame ignores the selected tile and the execution mode", () => {
  const f = R.frame(base(1));
  for (let t = 1; t <= 8; t++) assert.deepEqual(R.frame(base(t)), f);
  assert.deepEqual(R.frame(base(3, 0.5 * 8)), f); // tensor x8: ridge moved, frame did not
});

test("the frame holds every dot, the furthest ridge and the highest roof", () => {
  const f = R.frame(base(2));
  close(f.xMin, 0.125 / 2);
  close(f.xMax, 4 * 0.5 * 8);
  close(f.yMin, 8 * f.xMin); // the memory roof leaves from the corner
  close(f.yMax, 2 * 4 * 8);
  for (const p of points) {
    assert.ok(p.arithmeticIntensity > f.xMin && p.arithmeticIntensity < f.xMax);
  }
});

test("the roof is min(compute, bandwidth x intensity) and bends at the ridge", () => {
  const input = base(2);
  close(R.computeRoof(input), 4);
  close(R.roofAt(input, 0.25), 2);
  close(R.roofAt(input, 0.5), 4);
  close(R.roofAt(input, 3), 4);
  assert.equal(R.roofPart(0.25, 0.5), "slope");
  assert.equal(R.roofPart(0.5, 0.5), "flat"); // at the ridge: compute-bound, like regime
  assert.equal(R.roofPart(1, 0.5), "flat");
  const f = R.frame(input);
  const pts = R.roofPoints(f, 8, 4).split(" ").map((p) => p.split(",").map(Number));
  close(pts[0][0], R.PLOT.left);
  close(pts[0][1], R.PLOT.bottom);
  assert.ok(Math.abs(pts[1][0] - R.xPx(f, 0.5)) < 0.01);
  close(pts[1][1], pts[2][1]);
  close(pts[2][0], R.PLOT.right);
});

test("log axes: one octave is the same distance anywhere", () => {
  const f = R.frame(base(2));
  close(R.xPx(f, 0.5) - R.xPx(f, 0.25), R.xPx(f, 8) - R.xPx(f, 4));
  close(R.yPx(f, 2) - R.yPx(f, 4), R.yPx(f, 16) - R.yPx(f, 32));
  // On the slope a dot moves the same number of octaves on both axes.
  const dx = (R.xPx(f, 0.5) - R.xPx(f, 0.25)) / (R.PLOT.right - R.PLOT.left);
  const dy = (R.yPx(f, 2) - R.yPx(f, 4)) / (R.PLOT.bottom - R.PLOT.top);
  close(dx * Math.log2(f.xMax / f.xMin), dy * Math.log2(f.yMax / f.yMin));
});

test("tensor mode is detected from the ridge alone", () => {
  assert.equal(R.tensorActive(base(2)), false);
  assert.equal(R.tensorActive(base(2, 2)), true);
});

test("tile sizes with one intensity share a dot", () => {
  const g = R.groupTilePoints(points);
  assert.deepEqual(g.map((x) => x.label), ["T=1", "T=2", "T=3", "T=4-7", "T=8"]);
  assert.deepEqual(g[3].tiles, [4, 5, 6, 7]);
});

test("labels keep clear of the filled dot and of each other", () => {
  assert.deepEqual(R.labelledGroups([10, 20, 60, 100], [100], 30), [false, true, true, false]);
  assert.deepEqual(R.labelledGroups([10, 50], [], 30), [true, true]);
});

test("ticks are powers of two, thinned evenly", () => {
  assert.deepEqual(R.log2Ticks(0.0625, 16, 5), [0.0625, 0.25, 1, 4, 16]);
  assert.deepEqual(R.log2Ticks(0.5, 64, 4), [0.5, 2, 8, 32]);
  assert.equal(R.fmt(0.125), "0.125");
  assert.equal(R.fmt(4), "4");
  assert.equal(R.fmt(12.5), "12.5");
});

test("a response with no sweep still has a frame", () => {
  const f = R.frame({ ...base(2), tilePoints: null });
  assert.ok(f.xMin > 0 && f.xMax > f.xMin && f.yMax > f.yMin);
});

test("TI-001: the host link widens the frame to hold its roof and dot", () => {
  const plain = base(2);
  const link = { bytesPerCycle: plain.bytesPerCycle / 50, intensity: 0.2 };
  const f0 = R.frame(plain);
  const f1 = R.frame({ ...plain, link });
  assert.ok(f1.xMax >= (2 * plain.scalarMacsPerCycle) / link.bytesPerCycle);
  assert.ok(f1.yMin <= link.bytesPerCycle * link.intensity);
  assert.deepEqual(R.frame({ ...plain, link: null }), f0);
});
