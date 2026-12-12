// DCI-160: the layout behind ChassisView's three layers (bay gauges, host
// paths, floor strip). Run with `npm test` (node --test). The steps and the
// anatomy geometry are saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  FLOOR_FRACTION,
  bayFill,
  bayFills,
  floorStrip,
  hostArrows,
  readout,
  stripLayout,
} from "../src/chassisGlyphs.ts";
import type { Box, GlyphAnatomy, GlyphRegion, GlyphState } from "../src/chassisGlyphs.ts";

type Step = GlyphState & { step: number; activeRegions: string[] };
const FX = JSON.parse(
  readFileSync(new URL("./fixtures/join.json", import.meta.url), "utf8"),
) as { anatomy: GlyphAnatomy & { width: number; height: number }; floorPct: number; trace: Step[] };
const A = FX.anatomy;
const T = FX.trace;
const BASE = T[0].iopsThousands;
const region = (id: string): GlyphRegion => A.regions.find((r) => r.id === id)!;
const inside = (inner: Box, outer: Box) =>
  inner.x >= outer.x - 1e-9 &&
  inner.y >= outer.y - 1e-9 &&
  inner.x + inner.w <= outer.x + outer.w + 1e-9 &&
  inner.y + inner.h <= outer.y + outer.h + 1e-9;
const bay = (s: Step, side: "prior" | "elite") => bayFills(s, A).find((b) => b.side === side)!;

test("the floor the strip draws is the engine's", () => {
  assert.equal(FLOOR_FRACTION, FX.floorPct / 100);
});

test("steps 0 to 5: prior bay full, Elite bay empty", () => {
  for (const s of T.slice(0, 6)) {
    assert.equal(bay(s, "prior").pct, 100, `step ${s.step}`);
    assert.equal(bay(s, "elite").pct, 0, `step ${s.step}`);
    assert.equal(bay(s, "elite").fill.h, 0);
    assert.equal(bay(s, "prior").fill.h, bay(s, "prior").track.h);
  }
});

test("fills are 0, 66 and 100 at steps 5, 6 and 7, and the shares sum to 100", () => {
  assert.deepEqual([5, 6, 7].map((i) => bay(T[i], "elite").pct), [0, 66, 100]);
  assert.deepEqual([5, 6, 7].map((i) => bay(T[i], "prior").pct), [100, 34, 0]);
  assert.equal(bay(T[6], "elite").caption, "data 66 %");
  assert.equal(bay(T[6], "prior").caption, "data 34 %");
  for (const s of T) assert.equal(bay(s, "prior").pct + bay(s, "elite").pct, 100);
});

test("a gauge stays inside its bay and fills from the bottom", () => {
  for (const id of ["prior-bay", "elite-bay"]) {
    const r = region(id);
    for (const pct of [0, 34, 66, 100]) {
      const g = bayFill(pct, r);
      assert.ok(inside(g.track, r), id);
      assert.ok(inside(g.fill, g.track), id);
      assert.ok(Math.abs(g.fill.y + g.fill.h - (g.track.y + g.track.h)) < 1e-9);
      assert.ok(Math.abs(g.fill.h - (g.track.h * pct) / 100) < 1e-9);
    }
  }
  assert.equal(bayFill(140, region("prior-bay")).pct, 100);
  assert.equal(bayFill(-3, region("prior-bay")).pct, 0);
});

test("the prior bay stays empty after cutover and is labelled repurposed", () => {
  assert.equal(T[9].activeRegions.includes("prior-bay"), true);
  for (const i of [9, 10]) {
    assert.equal(bay(T[i], "prior").pct, 0);
    assert.equal(bay(T[i], "prior").repurposed, true);
    assert.equal(bay(T[i], "elite").repurposed, false);
  }
  for (const s of T.slice(0, 9)) assert.equal(bay(s, "prior").repurposed, false);
});

test("the host path goes to the prior ports through step 7 and the Elite's from step 8", () => {
  for (const s of T.slice(0, 8)) {
    const serving = hostArrows(s, A)!.arrows.filter((a) => a.mode === "serving");
    assert.equal(serving.length, 1);
    assert.equal(serving[0].target, "prior", `step ${s.step}`);
    assert.deepEqual(serving[0].portIds, ["prior-io-a", "prior-io-b"]);
  }
  for (const s of T.slice(8)) {
    const arrows = hostArrows(s, A)!.arrows;
    assert.equal(arrows.length, 1, `step ${s.step}`);
    assert.equal(arrows[0].mode, "serving");
    assert.equal(arrows[0].target, "elite");
    assert.deepEqual(arrows[0].portIds, ["elite-io-a", "elite-io-b"]);
  }
});

test("the standby path to the Elite is drawn on the rebalance steps only", () => {
  const standby = T.map((s) => hostArrows(s, A)!.arrows.filter((a) => a.mode === "standby"));
  assert.deepEqual(standby.map((a) => a.length), [0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0]);
  assert.equal(standby[6][0].target, "elite");
  assert.equal(standby[6][0].label, "mapped, standby");
});

test("the arrow carries the served figure", () => {
  const labels = T.map((s) => hostArrows(s, A)!.arrows.find((a) => a.mode === "serving")!.label);
  assert.deepEqual([...new Set(labels)], [
    "250K IOPS", "230K IOPS", "245K IOPS", "760K IOPS", "780K IOPS",
  ]);
});

test("no host path or tab crosses a region, and heads touch the ports", () => {
  const hits = (x0: number, y0: number, x1: number, y1: number, r: GlyphRegion) =>
    Math.max(x0, x1) > r.x + 1e-9 &&
    Math.min(x0, x1) < r.x + r.w - 1e-9 &&
    Math.max(y0, y1) > r.y + 1e-9 &&
    Math.min(y0, y1) < r.y + r.h - 1e-9;
  for (const s of T) {
    const g = hostArrows(s, A)!;
    for (const r of A.regions) {
      assert.ok(
        !hits(g.tab.x, g.tab.y, g.tab.x + g.tab.w, g.tab.y + g.tab.h, r),
        `tab over ${r.id}`,
      );
    }
    for (const a of g.arrows) {
      for (let i = 1; i < a.points.length; i++) {
        const [x0, y0] = a.points[i - 1];
        const [x1, y1] = a.points[i];
        assert.ok(x0 === x1 || y0 === y1, "segments are axis-aligned");
        for (const r of A.regions) {
          assert.ok(!hits(x0, y0, x1, y1, r), `step ${s.step}: ${a.target} path over ${r.id}`);
        }
      }
      const [pa, pb] = a.portIds.map(region);
      assert.equal(a.heads[0].y, pa.y + pa.h);
      assert.equal(a.heads[1].y, pb.y);
      for (const h of a.heads) assert.ok(h.x > pa.x && h.x < pa.x + pa.w);
    }
  }
});

test("floor fractions are 0.92 and 0.98 at steps 6 and 7, and the tick is never crossed", () => {
  assert.equal(floorStrip(T[6].iopsThousands, BASE).fraction, 0.92);
  assert.equal(floorStrip(T[7].iopsThousands, BASE).fraction, 0.98);
  assert.equal(floorStrip(T[6].iopsThousands, BASE).pctLabel, "92 %");
  assert.equal(floorStrip(T[7].iopsThousands, BASE).pctLabel, "98 %");
  for (const s of T) {
    const f = floorStrip(s.iopsThousands, BASE);
    assert.equal(f.tick, 0.85);
    assert.ok(f.aboveFloor, `step ${s.step}`);
    assert.ok(f.fill > f.tick, `step ${s.step}`);
    assert.ok(f.fill <= 1);
  }
  assert.equal(floorStrip(200, 250).aboveFloor, false);
});

test("after cutover the strip overflows into ×3.0 and ×3.1", () => {
  assert.deepEqual(
    T.map((s) => floorStrip(s.iopsThousands, BASE).overflow),
    [null, null, null, null, null, null, null, null, "×3.0", "×3.0", "×3.1"],
  );
  assert.equal(floorStrip(T[8].iopsThousands, BASE).fill, 1);
  assert.equal(floorStrip(T[8].iopsThousands, BASE).pctLabel, "100 %");
});

test("the strip sits in the clear band under the cluster network", () => {
  const L = stripLayout(A)!;
  const mesh = region("cluster-mesh");
  const top = mesh.y + mesh.h;
  const nextRow = Math.min(
    ...A.regions.filter((r) => r.y >= top && r.x + r.w > mesh.x).map((r) => r.y),
  );
  assert.ok(L.bar.y > top);
  assert.ok(L.tickLabelY < nextRow);
  assert.ok(L.extension.x > L.bar.x + L.bar.w);
  assert.ok(L.overflowLabelX > L.extension.x + L.extension.w);
  assert.ok(L.sealX <= mesh.x + mesh.w);
});

test("the readout says the three facts in words", () => {
  assert.match(readout(T[0], BASE), /^All of the estate's volumes are on the prior array\. Hosts are served through the prior array's ports\. Served IOPS is 100 % of the baseline, above the 85 % floor; downtime 0 s\.$/);
  assert.match(readout(T[6], BASE), /66 % of the estate's volumes are on the Elite and 34 % are still on the prior array/);
  assert.match(readout(T[6], BASE), /the Elite's are mapped and standing by/);
  assert.match(readout(T[6], BASE), /92 % of the baseline/);
  assert.match(readout(T[8], BASE), /Hosts are served through the Elite's ports\. Served IOPS is ×3\.0 the baseline/);
  assert.match(readout(T[9], BASE), /repurposed; the migrated data did not go back/);
});
