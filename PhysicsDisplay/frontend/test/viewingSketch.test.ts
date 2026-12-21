// DCI-312: the seat sketch's drawing geometry. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  cellOpacity, nearestProfile, normalEnd, panelPoint, panelPoints, thresholdRun,
} from "../src/viewingSketch.ts";

const W = 797.22, R = 1800;
const near = (a: number, b: number, tol = 1e-6) => assert.ok(Math.abs(a - b) <= tol, `${a} vs ${b}`);

test("a flat panel lies on the line z = 0", () => {
  assert.deepEqual(panelPoint(-100, null), { x: -100, z: 0 });
  assert.ok(panelPoints(W, null).every((p) => p.z === 0));
});

test("the curved panel's edges stand 44 mm forward of its centre", () => {
  const pts = panelPoints(W, R, 25);
  assert.equal(pts.length, 25);
  near(pts[12].x, 0); near(pts[12].z, 0);
  near(pts[0].z, 43.96, 0.01); near(pts[24].z, pts[0].z);
  near(pts[0].x, -pts[24].x);
  // Every point is R from the centre of curvature (0, R).
  for (const p of pts) near(Math.hypot(p.x, p.z - R), R, 1e-9);
});

test("the edge's normal passes through the centre of curvature", () => {
  const end = normalEnd(W / 2, R, R);
  near(end.x, 0, 1e-9); near(end.z, R, 1e-9);
  // On a flat panel it runs straight out.
  assert.deepEqual(normalEnd(W / 2, null, 500), { x: W / 2, z: 500 });
});

test("the nearest served profile is picked, and none from an empty list", () => {
  const profiles = [30, 35, 40, 70, 200].map((seatCm) => ({ seatCm }));
  assert.equal(nearestProfile(profiles, 70)?.seatCm, 70);
  assert.equal(nearestProfile(profiles, 36)?.seatCm, 35);
  assert.equal(nearestProfile(profiles, 500)?.seatCm, 200);
  assert.equal(nearestProfile([], 70), null);
});

test("cell opacity follows contrast over native, inside 0.08 to 1", () => {
  assert.equal(cellOpacity(3000, 3000), 1);
  assert.equal(cellOpacity(1500, 3000), 0.5);
  assert.equal(cellOpacity(10, 3000), 0.08);
  assert.equal(cellOpacity(4000, 3000), 1);
  assert.equal(cellOpacity(100, 0), 0);
});

test("the threshold run is the centre stretch at the threshold or better", () => {
  assert.deepEqual(thresholdRun([900, 1500, 3000, 1500, 900], 1500), [1, 3]);
  assert.deepEqual(thresholdRun([2000, 3000, 2000], 1500), [0, 2]);
  assert.equal(thresholdRun([900, 1000, 900], 1500), null);
});
