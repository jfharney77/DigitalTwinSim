import assert from "node:assert/strict";
import test from "node:test";
import {
  LABEL_W,
  UNITS_PER_MM,
  limitWords,
  mm,
  panSentence,
  reading,
  ruledMm,
  stripGeometry,
  winnerWords,
} from "../src/strip.ts";

const BOX = { x: 2, y: 40, w: 96, h: 7.5 };

test("both strips are ruled at one scale, so the 4K pixel is drawn two thirds the size", () => {
  const q = stripGeometry(BOX, 0.153, 0);
  const d = stripGeometry({ ...BOX, y: 50.5 }, 0.2292, 0);
  assert.equal(q.x0, 2 + LABEL_W);
  assert.equal(q.ruledW, 71);
  assert.ok(Math.abs(q.cellW - 0.153 * UNITS_PER_MM) < 1e-9);
  assert.ok(Math.abs(q.cellW / d.cellW - 0.153 / 0.2292) < 1e-9);
  assert.equal(q.cells, 16);
  assert.equal(d.cells, 11);
  assert.equal(q.barW, 0);
});

test("the whole pan fits the ruled part: 2.5 mm is the longest bar and is not cut", () => {
  assert.ok(ruledMm(BOX) > 2.5);
  const end = stripGeometry(BOX, 0.153, 2.5);
  assert.equal(end.barW, 70);
  assert.equal(end.barCut, false);
  const beyond = stripGeometry(BOX, 0.153, 3);
  assert.equal(beyond.barW, 71);
  assert.equal(beyond.barCut, true);
});

test("at the 4K panel's threshold the bar is exactly one cell", () => {
  const g = stripGeometry(BOX, 0.153, 36.72 / 240);
  assert.ok(Math.abs(g.barW - g.cellW) < 1e-9);
});

test("a strip narrower than its label has no ruled part", () => {
  const g = stripGeometry({ x: 0, y: 0, w: 10, h: 5 }, 0.153, 1);
  assert.equal(g.ruledW, 0);
  assert.equal(g.cells, 0);
  assert.equal(g.barW, 0);
});

test("readings say what sets the detail", () => {
  assert.equal(mm(2.5), "2.500");
  assert.equal(limitWords("pixel"), "set by the pixel");
  assert.equal(reading(0.153, "pixel"), "0.153 mm, set by the pixel");
  assert.equal(reading(0.1875, "motion"), "0.188 mm, set by movement");
  assert.equal(reading(0.2292, "both"), "0.229 mm, pixel and movement equal");
});

test("the sentence names the winner, or the tie", () => {
  assert.equal(
    panSentence(0, { detailMm: 0.153, limit: "pixel" }, { detailMm: 0.2292, limit: "pixel" }, "aw2725q"),
    "Standing still: AW2725Q 0.153 mm, set by the pixel; AW2725D 0.229 mm, set by the pixel. " +
      "The AW2725Q (4K, 240 Hz) shows the finer detail.",
  );
  assert.match(
    panSentence(55.008, { detailMm: 0.2292, limit: "motion" }, { detailMm: 0.2292, limit: "pixel" }, "tie"),
    /^At 55 mm a second: .* The two monitors show the same finest detail\.$/,
  );
  assert.equal(winnerWords("aw2725d"), "The AW2725D (QHD, 280 Hz) shows the finer detail");
});
