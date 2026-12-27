// DCI-376: the geometry behind ChassisView's chassis wall. Run with `npm test`
// (node --test). The regions are saved from the backend's anatomy and kept
// current by backend/tests/test_wall_constants.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  NIC_GBIT_S,
  NVLINK_GB_S_BIDIR,
  SPOKE_WIDTH,
  defaultGauge,
  fence,
  fencePath,
  gaugeText,
  gpuBoxes,
  labelBox,
  nicBoxes,
  railPieces,
  rails,
  spokes,
  switchBox,
  wallGauge,
  wallLit,
  wallSummary,
} from "../src/wallGeometry.ts";
import type { Box } from "../src/wallGeometry.ts";

const { regions, trace } = JSON.parse(
  readFileSync(new URL("./fixtures/wall.json", import.meta.url), "utf8"),
) as { regions: Box[]; trace: { phase: string; gpusInDomain: number; nicsUp: number }[] };

const inside = (b: Box, x: number, y: number) =>
  x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h;

test("the gauge is 7,200 against 800 GB/s, nine to one, computed", () => {
  const g = wallGauge(900, 400, 8);
  assert.equal(g.insideGBs, 7200);
  assert.equal(g.outGBs, 800);
  assert.equal(g.perGpuOutGBs, 100);
  assert.equal(g.ratio, 9);
  assert.deepEqual(defaultGauge(), wallGauge(NVLINK_GB_S_BIDIR, NIC_GBIT_S, 8));
  // The ratio moves with the inputs: a B200 board's 1,800 GB/s is 18 to 1.
  assert.equal(wallGauge(1800, 400, 8).ratio, 18);
  assert.deepEqual(gaugeText(g), {
    inside: "Inside: 8 × 900 GB/s = 7.2 TB/s",
    out: "Out: 8 × 400 Gb/s = 0.8 TB/s both ways",
  });
});

test("the fence encloses all eight GPUs and the NVSwitch and nothing else", () => {
  const f = fence(regions)!;
  const members = [...gpuBoxes(regions), switchBox(regions)!];
  assert.equal(members.length, 9);
  for (const b of members) {
    assert.ok(f.x <= b.x && f.y <= b.y, b.id);
    assert.ok(f.x + f.w >= b.x + b.w && f.y + f.h >= b.y + b.h, b.id);
  }
  const ids = new Set(members.map((b) => b.id));
  for (const b of regions.filter((r) => !ids.has(r.id))) {
    const overlapX = Math.min(f.x + f.w, b.x + b.w) - Math.max(f.x, b.x);
    assert.ok(overlapX <= 0, `${b.id} is outside the fence`);
  }
  assert.equal(f.pips.length, 8);
  for (const p of f.pips) assert.ok(p.y === f.y && p.x > f.x && p.x < f.x + f.w);
  assert.ok(f.label, "there is a gap between the GPU rows for the label");
  for (const b of regions) assert.ok(!inside(b, f.label!.x, f.label!.y), b.id);
  assert.match(fencePath(regions), /^M.*Z$/);
});

test("eight rails, each from its GPU into its own NIC, one ninth of a spoke", () => {
  const rs = rails(regions);
  const gpus = gpuBoxes(regions);
  const nics = nicBoxes(regions);
  assert.equal(rs.length, 8);
  rs.forEach((r, i) => {
    assert.equal(r.index, i + 1);
    assert.equal(nics[i].id, `nic-g${i + 1}`);
    assert.ok(inside(nics[i], r.x2, r.y2), `rail ${i + 1} ends inside nic-g${i + 1}`);
    assert.ok(inside(gpus[i], r.x1, r.y1), `rail ${i + 1} starts on gpu-g${i + 1}`);
    assert.equal(r.y1, r.y2, "a straight lane");
    assert.ok(Math.abs(r.width * 9 - SPOKE_WIDTH) < 1e-12);
    for (const other of nics) if (other !== nics[i]) assert.ok(!inside(other, r.x2, r.y2));
  });
  assert.equal(new Set(rs.map((r) => r.y1)).size, 8, "eight lanes, not a bus");
});

test("eight spokes, each from its GPU into the NVSwitch, clear of its rail", () => {
  const ss = spokes(regions);
  const rs = rails(regions);
  const gpus = gpuBoxes(regions);
  const sw = switchBox(regions)!;
  assert.equal(ss.length, 8);
  ss.forEach((s, i) => {
    assert.ok(inside(sw, s.x2, s.y2));
    assert.ok(inside(gpus[i], s.x1, s.y1 - s.width / 2) && inside(gpus[i], s.x1, s.y1 + s.width / 2));
    assert.equal(s.width, SPOKE_WIDTH);
    for (const r of rs) {
      assert.ok(Math.abs(r.y1 - s.y1) > (s.width + r.width) / 2, "no rail under a spoke");
    }
  });
});

test("the two counters decide what is lit, step by step", () => {
  const lit = trace.map((s) => wallLit(s, 8));
  assert.deepEqual(trace.map((s) => s.phase), ["off", "power", "post", "gpuinit", "fuse", "fabric", "ready"]);
  assert.deepEqual(lit.map((l) => l.pips), [0, 0, 0, 0, 8, 8, 8]);
  assert.deepEqual(lit.map((l) => l.fused), [false, false, false, false, true, true, true]);
  assert.deepEqual(lit.map((l) => l.rails), [0, 0, 0, 0, 0, 8, 8]);
  assert.deepEqual(lit.map((l) => l.gauge), [false, false, false, false, false, true, true]);
  assert.deepEqual(wallLit({ gpusInDomain: 99, nicsUp: -1 }, 8), { pips: 8, fused: true, rails: 0, gauge: false });
});

test("the screen-reader sentence follows the counters", () => {
  const g = defaultGauge();
  assert.match(wallSummary(trace[0], g), /open, 0 of 8 GPUs.*0 of 8 GPU-to-NIC rails up\.$/);
  assert.match(wallSummary(trace[4], g), /closed, 8 of 8 GPUs.*0 of 8 GPU-to-NIC rails up\.$/);
  assert.match(wallSummary(trace[5], g), /8 of 8 GPU-to-NIC rails up\. Inside: 8 × 900 GB\/s = 7\.2 TB\/s \(H100\/H200 boards\)\. Out: .*one part in 9 of inside\.$/);
});

test("a rail breaks where it would strike through a label, and nowhere else", () => {
  const rs = rails(regions);
  const pieces = rs.map((r) => railPieces(regions, r));
  // Rail 6 runs at y = 39.6, along the iDRAC label; the other seven are whole.
  assert.deepEqual(pieces.map((p) => p.length), [1, 1, 1, 1, 1, 2, 1, 1]);
  const idrac = labelBox(regions.find((r) => r.id === "idrac")!)!;
  assert.ok(idrac.y0 < rs[5].y1 && rs[5].y1 < idrac.y1);
  assert.deepEqual(pieces[5], [
    { x1: rs[5].x1, x2: idrac.x0 },
    { x1: idrac.x1, x2: rs[5].x2 },
  ]);
  for (const [i, r] of rs.entries()) {
    for (const b of regions.map(labelBox)) {
      if (!b || !(b.y0 < r.y1 && r.y1 < b.y1)) continue;
      for (const p of pieces[i]) assert.ok(p.x2 <= b.x0 || p.x1 >= b.x1);
    }
  }
});
