import assert from "node:assert/strict";
import { test } from "node:test";
import { arcminText, gauge, mmAndInches, ruler, rulerFraction, RULER_MAX_MM, RULER_MIN_MM } from "../src/chair.ts";

// The trace's own states (backend/app/engine.py).
const none = { input: "none" as const, linkGbps: 0, streamGbps: 0, streamPctOfLink: 0, compressedOnThisInput: "n/a" };
const tb = { input: "thunderbolt" as const, linkGbps: 25.92, streamGbps: 41.36, streamPctOfLink: 159.6, compressedOnThisInput: "yes" };
const mdp = { input: "mini-dp" as const, linkGbps: 52.22, streamGbps: 41.36, streamPctOfLink: 79.2, compressedOnThisInput: "no" };

const PANELS = [
  { id: "u3224kb", label: "UltraSharp 32 6K", vanishMm: 389.8 },
  { id: "u3225qe", label: "UltraSharp 32 4K", vanishMm: 624.3 },
  { id: "u5226kw", label: "UltraSharp 52 6K", vanishMm: 675.3 },
];
const at390 = {
  viewerDistanceMm: 390, pixelsPerDegree: 60.02, ppdFourK: 37.48, ppdFiftyTwo: 34.65,
  resolvablePixels: false, resolvableFourK: true, resolvableFiftyTwo: true,
};
const at635 = {
  viewerDistanceMm: 635, pixelsPerDegree: 97.73, ppdFourK: 61.03, ppdFiftyTwo: 56.42,
  resolvablePixels: false, resolvableFourK: false, resolvableFiftyTwo: true,
};

test("no cable, no gauge", () => {
  assert.equal(gauge(none), null);
});

test("on Thunderbolt the bar is full and the picture is compressed", () => {
  const g = gauge(tb)!;
  assert.equal(g.cable, "cable-tb");
  assert.equal(g.fraction, 1);
  assert.equal(g.compressed, true);
  assert.equal(g.text, "41.36 of 25.92 Gb/s");
  assert.equal(g.verdict, "compressed to fit (DSC)");
  assert.match(g.spoken, /41\.36 gigabits.*25\.92.*compressed/);
});

test("on Mini DisplayPort the picture takes 79.2% and is not compressed", () => {
  const g = gauge(mdp)!;
  assert.equal(g.cable, "cable-mdp");
  assert.ok(Math.abs(g.fraction - 0.792) < 1e-9);
  assert.equal(g.compressed, false);
  assert.equal(g.text, "41.36 of 52.22 Gb/s");
  assert.equal(g.verdict, "sent uncompressed");
  assert.match(g.spoken, /79\.2 percent.*uncompressed/);
});

test("the ruler runs from 250 to 950 mm and clamps outside it", () => {
  assert.equal(rulerFraction(RULER_MIN_MM), 0);
  assert.equal(rulerFraction(RULER_MAX_MM), 1);
  assert.equal(rulerFraction(600), 0.5);
  assert.equal(rulerFraction(100), 0);
  assert.equal(rulerFraction(2000), 1);
  assert.equal(rulerFraction(500, 500, 500), 0);
});

test("at 390 mm the eye sits on the 6K panel's line and only that panel has merged", () => {
  const r = ruler(PANELS, at390);
  assert.equal(r.eyeText, "eye at 390 mm");
  assert.ok(Math.abs(r.eyeAt - r.rows[0].vanishAt) < 0.001);
  assert.deepEqual(r.rows.map((x) => x.resolvable), [false, true, true]);
  assert.deepEqual(r.rows.map((x) => x.vanishText), ["390 mm", "624 mm", "675 mm"]);
  assert.deepEqual(r.rows.map((x) => x.ppdText), ["60.0", "37.5", "34.6"]);
  assert.deepEqual(r.rows.map((x) => x.label), ["32-inch 6K", "32-inch 4K", "52-inch 6K"]);
});

test("at a 25-inch desk the 4K panel has merged too and the 52-inch has not", () => {
  const r = ruler(PANELS, at635);
  assert.deepEqual(r.rows.map((x) => x.resolvable), [false, false, true]);
  assert.ok(r.eyeAt > r.rows[1].vanishAt && r.eyeAt < r.rows[2].vanishAt);
  assert.match(r.spoken, /635 millimetres/);
  assert.match(r.spoken, /32-inch 4K: 61\.0 pixels per degree, pixels merge/);
  assert.match(r.spoken, /52-inch 6K: 56\.4 pixels per degree, pixels can be separated/);
});

test("the lines are in order of pixel pitch", () => {
  const r = ruler(PANELS, at390);
  assert.ok(r.rows[0].vanishAt < r.rows[1].vanishAt && r.rows[1].vanishAt < r.rows[2].vanishAt);
});

test("an unknown panel falls back to the backend's label", () => {
  const r = ruler([{ id: "other", label: "Some panel", vanishMm: 500 }], at390);
  assert.equal(r.rows[0].label, "Some panel");
  assert.equal(r.rows[0].ppdText, "0.0");
});

test("formatting", () => {
  assert.equal(arcminText(1.2995), "1.30′");
  assert.equal(arcminText(0.9996), "1.00′");
  assert.equal(mmAndInches(389.8), "390 mm (15 in)");
  assert.equal(mmAndInches(635), "635 mm (25 in)");
});
