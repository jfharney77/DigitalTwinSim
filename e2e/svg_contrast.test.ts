// node --test e2e/svg_contrast.test.ts
// The WCAG helper's test vectors (DCI-035 step 2). The same vectors are in
// e2e/test_diagram_contrast.py for the Python copy of the formula.
import { test } from "node:test";
import assert from "node:assert/strict";
import { hexContrast, judge, over, parseColor, applyAllowList, type RawLabel } from "./svg_contrast.ts";

const r2 = (x: number) => Math.round(x * 100) / 100;

test("WCAG vectors", () => {
  assert.equal(r2(hexContrast("#000000", "#ffffff")), 21);
  assert.equal(r2(hexContrast("#777777", "#ffffff")), 4.48);
  // The four FactoryView values in the spec.
  assert.equal(r2(hexContrast("#e8eef7", "#233043")), 11.43);
  assert.equal(r2(hexContrast("#e8eef7", "#2596be")), 2.91);
  assert.equal(r2(hexContrast("#e8eef7", "#5fae4e")), 2.35);
  assert.equal(r2(hexContrast("#dce6f2", "#5fae4e")), 2.18);
});

test("colours parse the way computed styles print them", () => {
  assert.deepEqual(parseColor("rgb(1, 2, 3)"), [1, 2, 3, 1]);
  assert.deepEqual(parseColor("rgba(13, 20, 32, 0.72)"), [13, 20, 32, 0.72]);
  assert.deepEqual(parseColor("#fff"), [255, 255, 255, 1]);
  assert.equal(parseColor("none"), null);
  assert.deepEqual(over([0, 0, 0, 0.5], [255, 255, 255, 1]), [127.5, 127.5, 127.5, 1]);
});

const label = (fill: string, layers: [string, number][], extra: Partial<RawLabel> = {}): RawLabel => ({
  where: "svg > text", text: "x", fill, alpha: 1, groupOpacity: 1, fontPx: 12, weight: 400,
  layers: layers.map(([color, alpha]) => ({ color, alpha, kind: "rect" })), halo: null, byEye: null, ...extra,
});

test("judge composites translucent plates and fails a busy fill", () => {
  const bad = judge([label("rgb(232, 238, 247)", [["rgb(13, 20, 32)", 1], ["rgb(95, 174, 78)", 1]])]);
  assert.equal(bad.failing.length, 1);
  assert.equal(r2(bad.failing[0].ratio), 2.35);
  const plated = judge([label("rgb(232, 238, 247)", [["rgb(95, 174, 78)", 1], ["rgb(13, 20, 32)", 0.72]])]);
  assert.equal(plated.failing.length, 0);
  // Large text needs 3:1, not 4.5:1.
  const big = judge([label("rgb(232, 238, 247)", [["rgb(37, 150, 190)", 1]], { fontPx: 30 })]);
  assert.equal(big.failing.length, 1); // 2.91 < 3
});

test("gradients are reported for checking by eye, not guessed", () => {
  const v = judge([{ ...label("rgb(255, 255, 255)", []), layers: [{ color: "", alpha: 1, kind: "by-eye" }], byEye: "a gradient" }]);
  assert.equal(v.checked, 0);
  assert.equal(v.byEye.length, 1);
});

test("an allow-list entry needs a reason", () => {
  const f = judge([label("rgb(232, 238, 247)", [["rgb(95, 174, 78)", 1]])]).failing;
  assert.equal(applyAllowList("T", "r", f, [{ component: "T", text: "^x$", reason: "the label is decorative and repeated in the table below" }]).length, 0);
  assert.throws(() => applyAllowList("T", "r", f, [{ component: "T", text: "^x$", reason: "" }]));
});

test("a layer a tour has faded back is counted, not judged", () => {
  const v = judge([label("rgb(232, 238, 247)", [["rgb(95, 174, 78)", 1]], { groupOpacity: 0.2, alpha: 0.2 })]);
  assert.equal(v.failing.length, 0);
  assert.equal(v.faded, 1);
});
