// Unit tests for the pure halves of the accessible map and the reader's
// camera. Run: node --test packages/twin-ui/tests  (Node strips the types).
// twinkit/tests/test_palette.py runs this under pytest.
import test from "node:test";
import assert from "node:assert/strict";
import { nearestNeighbour } from "../src/components/a11y/neighbour.ts";
import {
  MAX_ZOOM,
  ZOOM_STEP,
  clampCamera,
  defaultCamera,
  isDefault,
  panBy,
  reveal,
  zoomAt,
} from "../src/components/panzoom/camera.ts";

const box = (id, x, y, w = 10, h = 10) => ({ id, x, y, w, h });
// Two rows of three, and a wide band under them.
const grid = [
  box("a", 0, 0), box("b", 20, 0), box("c", 40, 0),
  box("d", 0, 20), box("e", 20, 20), box("f", 40, 20),
  box("band", 0, 40, 50, 6),
];

test("an arrow moves along its row before it changes row", () => {
  assert.equal(nearestNeighbour(grid, "a", "right"), "b");
  assert.equal(nearestNeighbour(grid, "b", "right"), "c");
  assert.equal(nearestNeighbour(grid, "e", "left"), "d");
  assert.equal(nearestNeighbour(grid, "a", "down"), "d");
  assert.equal(nearestNeighbour(grid, "f", "up"), "c");
});

test("the edge of the map is an edge: no candidate, no wrap", () => {
  assert.equal(nearestNeighbour(grid, "c", "right"), null);
  assert.equal(nearestNeighbour(grid, "a", "up"), null);
  assert.equal(nearestNeighbour(grid, "a", "left"), null);
  assert.equal(nearestNeighbour(grid, "band", "down"), null);
});

test("a wide band is reached by its centre, and left again", () => {
  assert.equal(nearestNeighbour(grid, "e", "down"), "band");
  assert.equal(nearestNeighbour(grid, "band", "up"), "e");
});

test("a container sharing the centre is never a candidate, and ties go to the first drawn", () => {
  const nested = [box("outer", 0, 0, 30, 30), box("inner", 10, 10), box("right", 50, 10)];
  assert.equal(nearestNeighbour(nested, "inner", "up"), null);
  assert.equal(nearestNeighbour(nested, "inner", "right"), "right");
  const tie = [box("m", 20, 20), box("first", 40, 10), box("second", 40, 30)];
  assert.equal(nearestNeighbour(tie, "m", "right"), "first");
  assert.equal(nearestNeighbour(tie, "nope", "right"), null);
});

test("every region of a grid can be reached from every other by arrows", () => {
  for (const start of grid) {
    const seen = new Set([start.id]);
    const queue = [start.id];
    while (queue.length) {
      const id = queue.shift();
      for (const dir of ["up", "down", "left", "right"]) {
        const next = nearestNeighbour(grid, id, dir);
        if (next && !seen.has(next)) {
          seen.add(next);
          queue.push(next);
        }
      }
    }
    assert.equal(seen.size, grid.length, `from ${start.id}`);
  }
});

const bounds = { width: 100, height: 60 };

test("the default view is null, and zooming out from it stays null", () => {
  assert.equal(clampCamera(defaultCamera(bounds), bounds), null);
  assert.equal(zoomAt(null, bounds, 1 / ZOOM_STEP), null);
  assert.equal(panBy(null, bounds, 0.5, 0.5), null);
  assert.ok(isDefault(null, bounds));
});

test("zooming in and back out the same number of steps returns exactly the default", () => {
  let cam = null;
  for (let i = 0; i < 3; i++) cam = zoomAt(cam, bounds, ZOOM_STEP);
  assert.ok(cam && cam.w < bounds.width);
  for (let i = 0; i < 3; i++) cam = zoomAt(cam, bounds, 1 / ZOOM_STEP);
  assert.equal(cam, null);
});

test("the map cannot be lost: zoom and pan are clamped to it", () => {
  let cam = null;
  for (let i = 0; i < 40; i++) cam = zoomAt(cam, bounds, ZOOM_STEP, 0.9, 0.9);
  assert.ok(Math.abs(cam.w - bounds.width / MAX_ZOOM) < 1e-9);
  assert.ok(Math.abs(cam.h / cam.w - bounds.height / bounds.width) < 1e-9, "aspect is the map's");
  for (let i = 0; i < 200; i++) cam = panBy(cam, bounds, 1, 1);
  assert.ok(cam.x + cam.w <= bounds.width + 1e-9 && cam.y + cam.h <= bounds.height + 1e-9);
  for (let i = 0; i < 200; i++) cam = panBy(cam, bounds, -1, -1);
  assert.ok(cam.x >= 0 && cam.y >= 0);
  assert.deepEqual([cam.x, cam.y], [0, 0]);
});

test("zoom keeps the point under the pointer where it was", () => {
  const cam = zoomAt(null, bounds, 2, 0.25, 0.5);
  // The point a quarter of the way across was x=25; it still is.
  assert.ok(Math.abs(cam.x + cam.w * 0.25 - 25) < 1e-9);
  assert.ok(Math.abs(cam.y + cam.h * 0.5 - 30) < 1e-9);
});

test("reveal moves the window only when the region is outside it", () => {
  const cam = zoomAt(null, bounds, 4, 0, 0);
  assert.equal(reveal(cam, bounds, { x: 2, y: 2, w: 4, h: 4 }), cam);
  const moved = reveal(cam, bounds, { x: 90, y: 50, w: 4, h: 4 });
  assert.ok(moved.x + moved.w >= 92 && moved.y + moved.h >= 52);
  assert.equal(reveal(null, bounds, { x: 90, y: 50, w: 4, h: 4 }), null);
});
