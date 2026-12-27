// DCI-156: the arithmetic behind NodeView's lanes, air streaks and bank bar.
// Run with `npm test` (node --test). The trace and the map are saved from the
// backend and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  BANK_WATTS,
  STREAK_LENGTH,
  bankBar,
  lanes,
  streakCount,
  streakOpacity,
  streaks,
} from "../src/nodeGlyphs.ts";
import type { GlyphAnatomy, GlyphRegion } from "../src/nodeGlyphs.ts";

interface Step {
  step: number;
  phase: string;
  activeRegions: string[];
  powerWatts: number;
  fanWatts: number;
  fanPercent: number;
  gpuFabricPortsUp: number;
  pcieSlotsUsedForGpuNetworking: number;
}

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/trace.json", import.meta.url), "utf8"),
) as GlyphAnatomy & { bankWatts: number; trace: Step[] };

const kindOf = new Map(FX.regions.map((r) => [r.id, r.kind]));
const lanesAt = (i: number) => lanes(FX, new Set(FX.trace[i].activeRegions));
const gpuFansAt = (i: number): GlyphRegion[] => {
  const active = new Set(FX.trace[i].activeRegions);
  return FX.regions.filter(
    (r) => r.kind === "airflow" && r.id.startsWith("gpu-fans") && active.has(r.id),
  );
};
const nicX = Math.min(...FX.regions.filter((r) => r.kind === "supernic").map((r) => r.x));

test("the trace is the eight steps the drawing was designed against", () => {
  assert.equal(FX.trace.length, 8);
  assert.deepEqual(FX.trace.map((s) => s.powerWatts), [0, 120, 1500, 1900, 8400, 8900, 9300, 13000]);
});

test("eight lanes, each ending at its own port, and no hop is a slot", () => {
  const ls = lanesAt(6);
  assert.equal(ls.length, 8);
  assert.equal(new Set(ls.map((l) => l.end)).size, 8);
  for (const l of ls) {
    assert.equal(l.hops.length, 2);
    assert.equal(kindOf.get(l.gpu), "gpu");
    assert.equal(kindOf.get(l.hops[0].to), "supernic");
    assert.equal(kindOf.get(l.end), "fabricport");
    assert.equal(l.hops[l.hops.length - 1].to, l.end);
    for (const h of l.hops) {
      assert.notEqual(kindOf.get(h.from), "slot");
      assert.notEqual(kindOf.get(h.to), "slot");
    }
    assert.equal(l.slotsCrossed, 0);
  }
});

test("the slots the lanes cross are the trace's counter, zero on every step", () => {
  for (const s of FX.trace) {
    const crossed = lanesAt(s.step).reduce((n, l) => n + l.slotsCrossed, 0);
    assert.equal(crossed, s.pcieSlotsUsedForGpuNetworking);
    assert.equal(crossed, 0);
  }
});

test("hops light with the trace: none before the tray, the first at bring-up, all at ports", () => {
  const lit = (i: number) => lanesAt(i).map((l) => l.hops.map((h) => h.lit));
  for (const i of [0, 1, 2, 3]) assert.ok(lit(i).every((l) => l.every((h) => !h)), `step ${i}`);
  // Tray bring-up powers GPUs and SuperNICs together; the ports are not up.
  assert.ok(lit(4).every((l) => l[0] && !l[1]));
  assert.ok(lit(6).every((l) => l[0] && l[1]));
  assert.ok(lit(7).every((l) => l[0] && l[1]));
  // Solid lanes need all eight ports: steps 6 and 7 only.
  assert.deepEqual(FX.trace.map((s) => s.gpuFabricPortsUp >= 8), [false, false, false, false, false, false, true, true]);
});

test("lanes follow the links, not the ids", () => {
  const odd: GlyphAnatomy = {
    regions: [
      { id: "a", kind: "gpu", x: 0, y: 0, w: 1, h: 1 },
      { id: "b", kind: "slot", x: 2, y: 0, w: 1, h: 1 },
      { id: "c", kind: "fabricport", x: 4, y: 0, w: 1, h: 1 },
      { id: "lonely", kind: "gpu", x: 0, y: 2, w: 1, h: 1 },
    ],
    links: [
      { kind: "fabric", a: "a", b: "b" },
      { kind: "fabric", a: "b", b: "c" },
      { kind: "nvlink", a: "lonely", b: "c" },
    ],
  };
  const ls = lanes(odd, new Set(["a", "b"]));
  assert.equal(ls.length, 1);
  assert.equal(ls[0].end, "c");
  assert.equal(ls[0].slotsCrossed, 1);
  assert.deepEqual(ls[0].hops.map((h) => h.lit), [true, false]);
});

test("streak counts per fan follow the fan speed: 0, 0, 2, 3, 4, 4, 4, 6", () => {
  assert.deepEqual(FX.trace.map((s) => streakCount(s.fanPercent)), [0, 0, 2, 3, 4, 4, 4, 6]);
  assert.deepEqual([30, 45, 60, 65, 90].map(streakCount), [2, 3, 4, 4, 6]);
});

test("no GPU-fan streaks before step 3: the 30% at POST is the CPU fans", () => {
  const drawn = FX.trace.map((s) => streaks(s.fanPercent, gpuFansAt(s.step), nicX).length);
  assert.deepEqual(drawn, [0, 0, 0, 9, 12, 12, 12, 18]);
  // Step 3: the GPU fans run while no GPU is active.
  const active3 = new Set(FX.trace[3].activeRegions);
  assert.ok(!FX.regions.some((r) => r.kind === "gpu" && active3.has(r.id)));
});

test("streaks start at their fan, stay inside its rows and stop short of the SuperNICs", () => {
  for (const s of FX.trace) {
    const fans = gpuFansAt(s.step);
    const byId = new Map(fans.map((f) => [f.id, f]));
    for (const k of streaks(s.fanPercent, fans, nicX)) {
      const fan = byId.get(k.fan)!;
      assert.ok(k.x1 > fan.x + fan.w);
      assert.ok(k.x2 < nicX);
      assert.ok(Math.abs(k.x2 - k.x1 - STREAK_LENGTH) < 1e-9);
      assert.equal(k.y1, k.y2);
      assert.ok(k.y1 > fan.y && k.y1 < fan.y + fan.h);
    }
  }
});

test("streaks keep off the rows the GPU labels sit on", () => {
  const bands = FX.regions.filter((r) => r.kind === "gpu").map((r) => ({ y0: r.y + 0.4, y1: r.y + 3.4 }));
  for (const s of FX.trace) {
    const fans = gpuFansAt(s.step);
    const ks = streaks(s.fanPercent, fans, nicX, bands);
    assert.equal(ks.length, fans.length * streakCount(s.fanPercent));
    const byId = new Map(fans.map((f) => [f.id, f]));
    for (const k of ks) {
      const fan = byId.get(k.fan)!;
      assert.ok(k.y1 >= fan.y && k.y1 <= fan.y + fan.h);
      for (const b of bands) assert.ok(k.y1 <= b.y0 || k.y1 >= b.y1, `step ${s.step} y ${k.y1}`);
    }
    // No two streaks of one fan share a row.
    for (const f of fans) {
      const ys = ks.filter((k) => k.fan === f.id).map((k) => k.y1);
      assert.equal(new Set(ys).size, ys.length);
    }
  }
});

test("streak opacity rises with the fan speed and stays reduced", () => {
  const o = [30, 45, 60, 65, 90].map(streakOpacity);
  for (let i = 1; i < o.length; i++) assert.ok(o[i] > o[i - 1]);
  assert.ok(o[0] > 0 && o[o.length - 1] <= 0.65);
});

test("the bank constant is the engine's", () => {
  assert.equal(BANK_WATTS, FX.bankWatts);
  assert.equal(BANK_WATTS, 19200);
});

test("bank fractions: 0.4375 at step 4 and 0.6771 at step 7", () => {
  const at = (i: number) => bankBar(FX.trace[i].powerWatts, FX.trace[i].fanWatts, BANK_WATTS);
  const b4 = at(4);
  assert.equal(b4.fanFrac + b4.restFrac, 0.4375);
  assert.equal(b4.label, "8,400 of 19,200 W");
  assert.equal(b4.shareLabel, "43.8% of one bank");
  assert.equal(b4.fanLabel, "fans 700 W, 8.3% of the draw");
  const b7 = at(7);
  assert.equal((b7.fanFrac + b7.restFrac).toFixed(4), "0.6771");
  assert.equal(b7.fanFrac, 1600 / 19200);
  assert.equal(b7.label, "13,000 of 19,200 W");
  assert.equal(b7.shareLabel, "67.7% of one bank");
  assert.equal(b7.fanLabel, "fans 1,600 W, 12.3% of the draw");
});

test("the bar never overfills and reads zero when dark", () => {
  const dark = bankBar(0, 0, BANK_WATTS);
  assert.equal(dark.fanFrac + dark.restFrac, 0);
  assert.equal(dark.label, "0 of 19,200 W");
  assert.equal(dark.fanLabel, "fans 0 W");
  const over = bankBar(25000, 2000, BANK_WATTS);
  assert.ok(over.fanFrac + over.restFrac <= 1);
  for (const s of FX.trace) {
    const b = bankBar(s.powerWatts, s.fanWatts, BANK_WATTS);
    assert.ok(b.fanFrac >= 0 && b.restFrac >= 0 && b.fanFrac + b.restFrac < 1);
  }
});
