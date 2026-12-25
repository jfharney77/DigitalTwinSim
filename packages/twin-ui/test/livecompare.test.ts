// LiveCompare's geometry: a crop that keeps its shape, and a drawing turned to
// match a picture whose front is at the bottom.
import { test } from "node:test";
import assert from "node:assert/strict";
import { boundsOf, cropFor, imageStyle, mapWindow, turned, type Point } from "../src/components/livecompare/crop.ts";

const near = (a: number, b: number, e = 1e-6) => assert.ok(Math.abs(a - b) < e, `${a} is not ${b}`);
const box = (x0: number, y0: number, x1: number, y1: number): Point[] => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
const PORTRAIT = { width: 1200, height: 1600 };

test("the bounds of an outline are its extremes", () => {
  assert.deepEqual(boundsOf([[0.5, 0.25], [0.75, 0.5], [0.25, 0.75]]), { x: 0.25, y: 0.25, w: 0.5, h: 0.5 });
});

for (const [name, points] of Object.entries({
  "a small part": box(0.4, 0.4, 0.45, 0.5),
  "a part in the corner": box(0, 0, 0.05, 0.05),
  "a part along the whole edge": box(0.02, 0.95, 0.98, 1),
  "the whole picture": box(0, 0, 1, 1),
})) {
  test(`the crop of ${name} is the thumbnail's shape, inside the picture`, () => {
    const c = cropFor(points, PORTRAIT, 4 / 3);
    near((c.w * PORTRAIT.width) / (c.h * PORTRAIT.height), 4 / 3);
    assert.ok(c.x >= -1e-9 && c.y >= -1e-9 && c.x + c.w <= 1 + 1e-9 && c.y + c.h <= 1 + 1e-9, JSON.stringify(c));
  });
}

test("a part is wholly in its crop unless the picture is too narrow for it", () => {
  const b = { x: 0.4, y: 0.4, w: 0.05, h: 0.1 };
  const c = cropFor(box(0.4, 0.4, 0.45, 0.5), PORTRAIT, 4 / 3);
  assert.ok(c.x <= b.x && c.y <= b.y && c.x + c.w >= b.x + b.w && c.y + c.h >= b.y + b.h);
});

test("the image is scaled and moved so that the crop fills the frame", () => {
  assert.deepEqual(imageStyle({ x: 0.25, y: 0.5, w: 0.5, h: 0.25 }), { width: "200%", height: "400%", left: "-50%", top: "-200%" });
});

test("front at the bottom turns the drawing a quarter turn; otherwise it stays", () => {
  const bay = { x: 0, y: 2, w: 10, h: 50 }; // full depth of the front edge, on the left
  assert.deepEqual(turned(bay, 100, "left"), bay);
  assert.deepEqual(turned(bay, 100, "angled"), bay);
  assert.deepEqual(turned(bay, 100, "bottom"), { x: 2, y: 90, w: 50, h: 10 });
});

test("the window on the drawing is centred on the part", () => {
  const w = mapWindow({ x: 40, y: 20, w: 10, h: 10 }, { width: 100, height: 58 }, 4 / 3);
  near(w.x + w.w / 2, 45);
  near(w.y + w.h / 2, 25);
  near(w.w / w.h, 4 / 3);
});
