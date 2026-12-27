// DCI-384: the pair's four layers, on the engine's own map and default trace
// (backend/tests/test_frontend_fixture.py keeps the fixture equal to both).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  TICK_H,
  TICK_W,
  describePair,
  driveLink,
  drivePips,
  isSymmetric,
  mirrorPath,
  pairTicks,
  partnerOf,
  pipCount,
  seam,
  sideOf,
  since,
  symmetricSteps,
  vaultArrows,
} from "../src/pairMarks.ts";
import type { Rect, Step } from "../src/pairMarks.ts";

const { regions, trace } = JSON.parse(
  readFileSync(new URL("./fixtures/pair.json", import.meta.url), "utf8"),
) as { regions: Rect[]; trace: Step[] };
const region = (id: string) => regions.find((r) => r.id === id)!;
const inside = ([x, y]: [number, number], r: Rect) =>
  x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h;
const overlap = (p: { x: number; y: number; w: number; h: number }, q: typeof p) =>
  p.x < q.x + q.w && q.x < p.x + p.w && p.y < q.y + q.h && q.y < p.y + p.h;

test("partners are found by suffix, and shared parts have none", () => {
  assert.equal(partnerOf("cpu-a"), "cpu-b");
  assert.equal(partnerOf("cpu-b"), "cpu-a");
  assert.equal(partnerOf("iomod-a1"), "iomod-b1");
  assert.equal(partnerOf("iomod-b2"), "iomod-a2");
  assert.equal(partnerOf("fabric-bus"), null);
  assert.equal(partnerOf("dme"), null);
  assert.equal(sideOf("fabric-a"), "a");
  assert.equal(sideOf("fabric-bus"), null);
  for (const r of regions) {
    const partner = partnerOf(r.id);
    if (partner) assert.ok(regions.some((o) => o.id === partner), `${r.id} has no ${partner}`);
  }
});

test("all 13 powered steps of the default trace light both nodes alike", () => {
  assert.deepEqual(symmetricSteps(trace), { powered: 13, symmetric: 13, broken: [] });
  assert.equal(trace.length, 14);
  assert.equal(trace[0].activeRegions.length, 0);
});

test("the count is computed: break one step and it says which", () => {
  const altered = trace.map((s, i) =>
    i === 5 ? { ...s, activeRegions: s.activeRegions.filter((id) => id !== "cpu-b") } : s,
  );
  assert.deepEqual(symmetricSteps(altered), { powered: 13, symmetric: 12, broken: [5] });
  assert.equal(isSymmetric(["cpu-a", "dme"]), false);
  assert.equal(isSymmetric(["dme", "fabric-bus"]), true);
});

test("only cpu-a lit gives one unmatched tick", () => {
  const { ticks, unmatched } = pairTicks(["cpu-a"], regions);
  assert.equal(ticks.length, 1);
  assert.deepEqual(unmatched, ["cpu-a"]);
  assert.equal(ticks[0].matched, false);
  assert.equal(ticks[0].side, "a");
});

test("the seam sits between the nodes, clear of the shared bus", () => {
  const line = seam(regions)!;
  assert.equal(line.y, 26);
  const bus = region("fabric-bus");
  assert.deepEqual(line.segments, [
    [10.5, bus.x],
    [bus.x + bus.w, 99],
  ]);
});

test("every step's ticks pair up, sit on their own side and never overlap", () => {
  const line = seam(regions)!;
  for (const s of trace) {
    const { ticks, unmatched } = pairTicks(s.activeRegions, regions);
    assert.deepEqual(unmatched, []);
    const a = ticks.filter((t) => t.side === "a");
    const b = ticks.filter((t) => t.side === "b");
    assert.equal(a.length, b.length);
    assert.equal(ticks.length, s.activeRegions.filter((id) => sideOf(id)).length);
    for (const t of a) {
      assert.ok(t.y + TICK_H < line.y);
      const twin = b.find((o) => o.id === partnerOf(t.id))!;
      assert.equal(twin.x, t.x);
      assert.ok(twin.y > line.y);
    }
    const boxes = ticks.map((t) => ({ x: t.x, y: t.y, w: TICK_W, h: TICK_H }));
    boxes.forEach((p, i) => boxes.slice(i + 1).forEach((q) => assert.ok(!overlap(p, q))));
  }
});

test("a tick keeps its place whatever else is lit", () => {
  const alone = pairTicks(["vault-a", "vault-b"], regions).ticks[0];
  const crowded = pairTicks(trace[13].activeRegions, regions).ticks.find((t) => t.id === "vault-a")!;
  assert.deepEqual(alone, crowded);
});

test("vault arrows appear on vault steps only, cache to its own vault", () => {
  const steps = trace.map((s, i) => (vaultArrows(s, regions).length > 0 ? i : -1)).filter((i) => i >= 0);
  assert.deepEqual(steps, [4]);
  assert.deepEqual(vaultArrows(null, regions), []);
  const arrows = vaultArrows(trace[4], regions);
  assert.deepEqual(arrows.map((a) => a.side), ["a", "b"]);
  for (const a of arrows) {
    assert.ok(inside(a.from, region(`cache-${a.side}`)));
    assert.ok(inside(a.to, region(`vault-${a.side}`)));
    assert.equal(a.from[1], a.to[1]);
    assert.equal(a.dashed, true);
  }
  assert.equal(vaultArrows(trace[4], regions, true)[0].dashed, false);
  // Step 13 lights cache and vault too, and is not a vault step.
  assert.ok(trace[13].activeRegions.includes("vault-a"));
  assert.deepEqual(vaultArrows(trace[13], regions), []);
});

test("the mirror path goes through exactly fabric-a, fabric-bus, fabric-b", () => {
  const path = mirrorPath(regions)!;
  assert.deepEqual(path.via, ["fabric-a", "fabric-bus", "fabric-b"]);
  const [start, a, onBusA, onBusB, b, end] = path.points;
  assert.ok(inside(start, region("cache-a")));
  assert.ok(inside(a, region("fabric-a")));
  assert.ok(inside(onBusA, region("fabric-bus")));
  assert.ok(inside(onBusB, region("fabric-bus")));
  assert.ok(inside(b, region("fabric-b")));
  assert.ok(inside(end, region("cache-b")));
  const fabric = regions.filter((r) => r.kind === "fabric").map((r) => r.id).sort();
  assert.deepEqual([...path.via].sort(), fabric);
  // Right angles only.
  for (let i = 1; i < path.points.length; i++) {
    const [p, q] = [path.points[i - 1], path.points[i]];
    assert.ok(p[0] === q[0] || p[1] === q[1]);
  }
});

test("the mirror link starts at services and the drives light at step 8", () => {
  const mirror = trace.map((_, i) => since(trace, i, "services"));
  assert.equal(mirror.indexOf(true), 10);
  assert.ok(mirror.slice(10).every(Boolean));
  const lit = trace.map((_, i) => since(trace, i, "drives"));
  assert.equal(lit.indexOf(true), 8);
  assert.ok(lit.slice(8).every(Boolean));
  assert.equal(since(trace, 13, "no-such-phase"), false);
});

test("48 pips, read from the label, inside the enclosure with no overlap", () => {
  const dme = region("dme");
  assert.equal(pipCount(dme.label), 48);
  assert.equal(pipCount("24x NVMe DME"), 24);
  assert.equal(pipCount("NVMe DME"), 0);
  const pips = drivePips(dme, pipCount(dme.label));
  assert.equal(pips.length, 48);
  for (const p of pips) {
    assert.ok(p.x >= dme.x && p.x + p.w <= dme.x + dme.w);
    assert.ok(p.y >= dme.y && p.y + p.h <= dme.y + dme.h);
    // The middle third is the label's.
    assert.ok(p.x + p.w < dme.x + dme.w * 0.36 || p.x > dme.x + dme.w * 0.64);
  }
  pips.forEach((p, i) => pips.slice(i + 1).forEach((q) => assert.ok(!overlap(p, q))));
  assert.equal(drivePips(dme, 24).length, 24);
  assert.deepEqual(drivePips(dme, 0), []);
});

test("the drives join the fabric bus, not a node", () => {
  const link = driveLink(regions)!;
  const dme = region("dme");
  const bus = region("fabric-bus");
  assert.deepEqual(link.from, [dme.x + dme.w, 26]);
  assert.deepEqual(link.to, [bus.x, 26]);
  for (const r of regions) {
    if (sideOf(r.id)) assert.ok(!inside([(link.from[0] + link.to[0]) / 2, 26], r));
  }
});

test("the description follows the step", () => {
  assert.match(describePair(trace, 0, regions), /13 of 13 powered steps/);
  assert.match(describePair(trace, 0, regions), /No node part is lit/);
  assert.match(describePair(trace, 0, regions), /48 drives in the enclosure are not yet discovered/);
  assert.match(describePair(trace, 4, regions), /2 parts are lit on each node/);
  assert.match(describePair(trace, 4, regions), /dashed arrow/);
  assert.doesNotMatch(describePair(trace, 5, regions), /dashed arrow/);
  assert.doesNotMatch(describePair(trace, 9, regions), /joins the two caches/);
  assert.match(describePair(trace, 10, regions), /joins the two caches/);
  assert.match(describePair(trace, 8, regions), /48 drives in the enclosure are lit/);
  const altered = trace.map((s, i) => (i === 5 ? { ...s, activeRegions: ["cpu-a"] } : s));
  assert.match(describePair(altered, 5, regions), /12 of 13/);
  assert.match(describePair(altered, 5, regions), /without their partner: Xeon · Node A/);
});
