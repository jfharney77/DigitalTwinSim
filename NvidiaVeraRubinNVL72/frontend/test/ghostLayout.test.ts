// DCI-111: the geometry of the cabled counterfactual's ghost on TrayView.
// Run with `npm test` (node --test). The anatomy and both traces are saved
// from the engine and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  STRAND_GAP,
  disturbedLabel,
  ghostPaths,
  loosePaths,
  mateState,
  strandCount,
} from "../src/ghostLayout.ts";
import type { GhostAnatomy, GhostCount, GhostPath, Pt } from "../src/ghostLayout.ts";

interface Step {
  step: number;
  phase: string;
  matedConnections: string[];
  cfInternalCables: number;
  cfInternalHoses: number;
  cfGhosts: GhostCount[];
  cfGhostsDisturbed: GhostCount[];
  unverifiedMates: string[];
  matesDisturbed: number;
  cfCablesDisturbed: number;
  cfHosesDisturbed: number;
}

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/ghosts.json", import.meta.url), "utf8"),
) as { anatomy: GhostAnatomy; assemble: Step[]; moduleNotSeated: Step[] };

const A = FX.anatomy;
const TRACES: [string, Step[]][] = [
  ["assemble", FX.assemble],
  ["module-not-seated", FX.moduleNotSeated],
];
const at = (phase: string) => FX.assemble.find((s) => s.phase === phase)!;
const of = (paths: GhostPath[], kind: string) => paths.filter((p) => p.kind === kind);

const tray = A.regions.filter((r) => r.inTray);
const BOX = {
  x0: Math.min(...tray.map((r) => r.x)),
  y0: Math.min(...tray.map((r) => r.y)),
  x1: Math.max(...tray.map((r) => r.x + r.w)),
  y1: Math.max(...tray.map((r) => r.y + r.h)),
};

function segments(p: GhostPath): [Pt, Pt][] {
  return p.points.slice(1).map((b, i) => [p.points[i], b]);
}

// Proper or touching intersection of two segments.
function cross(a: [Pt, Pt], b: [Pt, Pt]): boolean {
  const d = (p: Pt, q: Pt, r: Pt) => (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x);
  const on = (p: Pt, q: Pt, r: Pt) =>
    Math.min(p.x, q.x) - 1e-9 <= r.x && r.x <= Math.max(p.x, q.x) + 1e-9 &&
    Math.min(p.y, q.y) - 1e-9 <= r.y && r.y <= Math.max(p.y, q.y) + 1e-9;
  const d1 = d(b[0], b[1], a[0]);
  const d2 = d(b[0], b[1], a[1]);
  const d3 = d(a[0], a[1], b[0]);
  const d4 = d(a[0], a[1], b[1]);
  if (((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0))) return true;
  if (Math.abs(d1) < 1e-9 && on(b[0], b[1], a[0])) return true;
  if (Math.abs(d2) < 1e-9 && on(b[0], b[1], a[1])) return true;
  if (Math.abs(d3) < 1e-9 && on(a[0], a[1], b[0])) return true;
  if (Math.abs(d4) < 1e-9 && on(a[0], a[1], b[1])) return true;
  return false;
}

function intersect(p: GhostPath, q: GhostPath): boolean {
  return segments(p).some((a) => segments(q).some((b) => cross(a, b)));
}

test("strands drawn equal the counterfactual counters on every step of both traces", () => {
  for (const [name, trace] of TRACES) {
    for (const s of trace) {
      const paths = ghostPaths(A, s.cfGhosts);
      assert.equal(of(paths, "cable").length, s.cfInternalCables, `${name} ${s.phase} cables`);
      assert.equal(of(paths, "hose").length, s.cfInternalHoses, `${name} ${s.phase} hoses`);
      assert.equal(strandCount(s.cfGhosts, "cable"), s.cfInternalCables);
      assert.equal(strandCount(s.cfGhosts, "hose"), s.cfInternalHoses);
      assert.equal(new Set(paths.map((p) => p.id)).size, paths.length, "strand ids are unique");
    }
  }
});

test("ten ghost cables and ten ghost hoses once the front bays are in, none before a module", () => {
  assert.equal(ghostPaths(A, at("kit").cfGhosts).length, 0);
  assert.equal(ghostPaths(A, at("midplane").cfGhosts).length, 0);
  const paths = ghostPaths(A, at("frontbays").cfGhosts);
  assert.equal(of(paths, "cable").length, 10);
  assert.equal(of(paths, "hose").length, 10);
  // Two cables and two hoses on each of the five modules.
  const modules = new Set(paths.map((p) => p.module));
  assert.equal(modules.size, 5);
  for (const m of modules) {
    assert.equal(paths.filter((p) => p.module === m && p.kind === "cable").length, 2, m);
    assert.equal(paths.filter((p) => p.module === m && p.kind === "hose").length, 2, m);
  }
});

test("no strand leaves the tray, and each runs from its module onto the assembly", () => {
  const byId = new Map(A.regions.map((r) => [r.id, r]));
  const inside = (r: { x: number; y: number; w: number; h: number }, p: Pt) =>
    p.x >= r.x - 1e-9 && p.x <= r.x + r.w + 1e-9 && p.y >= r.y - 1e-9 && p.y <= r.y + r.h + 1e-9;
  for (const p of ghostPaths(A, at("frontbays").cfGhosts)) {
    for (const pt of p.points) {
      assert.ok(pt.x >= BOX.x0 && pt.x <= BOX.x1 && pt.y >= BOX.y0 && pt.y <= BOX.y1, p.id);
    }
    const c = A.connections.find((o) => o.id === p.connection)!;
    assert.ok(inside(byId.get(c.source)!, p.points[0]), `${p.id} starts in its module`);
    assert.ok(inside(byId.get(c.target)!, p.points[p.points.length - 1]), `${p.id} ends on the assembly`);
    // One dog-leg: two bends, every segment axis-aligned.
    assert.equal(p.points.length, 4);
    for (const [a, b] of segments(p)) assert.ok(a.x === b.x || a.y === b.y, p.id);
  }
});

test("no two strands touch: not a module's cable and hose, and not two parallel strands", () => {
  const paths = ghostPaths(A, at("frontbays").cfGhosts);
  for (let i = 0; i < paths.length; i++) {
    for (let j = i + 1; j < paths.length; j++) {
      assert.ok(!intersect(paths[i], paths[j]), `${paths[i].id} meets ${paths[j].id}`);
    }
  }
  // Parallel strands of one ghost keep their gap along the whole run.
  const pair = paths.filter((p) => p.connection === "mate-bay-left");
  assert.equal(pair.length, 2);
  assert.ok(Math.abs(Math.abs(pair[0].points[0].y - pair[1].points[0].y) - STRAND_GAP) < 1e-9);
  assert.ok(Math.abs(Math.abs(pair[0].points[1].x - pair[1].points[1].x) - STRAND_GAP) < 1e-9);
});

test("at service the pulled bay's strands are out of the tray's joins and laid beside the bay", () => {
  const s = at("service");
  const inPlace = ghostPaths(A, s.cfGhosts);
  assert.equal(inPlace.filter((p) => p.module === "bay-left").length, 0);
  assert.equal(inPlace.length, 16);
  const loose = loosePaths(A, s.cfGhostsDisturbed);
  assert.equal(of(loose, "cable").length, s.cfCablesDisturbed);
  assert.equal(of(loose, "hose").length, s.cfHosesDisturbed);
  const bay = A.regions.find((r) => r.id === "bay-left")!;
  for (const p of loose) {
    assert.equal(p.module, "bay-left");
    for (const pt of p.points) {
      // Beside the bay: outside its rectangle, inside the tray's outline.
      assert.ok(pt.y < bay.y || pt.y > bay.y + bay.h, p.id);
      assert.ok(pt.y >= BOX.y0 && pt.y <= BOX.y1 && pt.x >= BOX.x0 && pt.x <= BOX.x1, p.id);
    }
    for (const q of inPlace) assert.ok(!intersect(p, q), `${p.id} meets ${q.id}`);
  }
  assert.equal(new Set(loose.map((p) => p.points[0].y)).size, loose.length, "one row per strand");
});

test("the swap label reads the engine's two disturbed counters and sits clear of the bay", () => {
  for (const phase of ["service", "returned"]) {
    const s = at(phase);
    const loose = phase === "service" ? loosePaths(A, s.cfGhostsDisturbed).length : 0;
    const label = disturbedLabel(A, s.cfGhostsDisturbed, loose)!;
    assert.equal(label.text, `${s.cfCablesDisturbed} cables, ${s.cfHosesDisturbed} hoses to undo`);
    assert.equal(label.text, "2 cables, 2 hoses to undo");
    assert.equal(label.module, "bay-left");
    const bay = A.regions.find((r) => r.id === "bay-left")!;
    assert.ok(label.y < bay.y && label.y > BOX.y0, `${phase}: ${label.y}`);
  }
  assert.equal(disturbedLabel(A, at("run").cfGhostsDisturbed, 0), null);
  // At returned the bay's strands are back in place, in the tray's joins.
  assert.equal(ghostPaths(A, at("returned").cfGhosts).filter((p) => p.module === "bay-left").length, 4);
});

test("mates are hollow before the test, filled after it, and two are ringed at returned", () => {
  const states = (s: Step) =>
    A.connections
      .filter((c) => c.scope === "internal")
      .map((c) => mateState(c.id, new Set(s.matedConnections), new Set(s.unverifiedMates), s.matesDisturbed > 0));
  const count = (s: Step, v: string) => states(s).filter((x) => x === v).length;
  assert.equal(count(at("kit"), "open"), 10);
  assert.equal(count(at("compute"), "unverified"), 4);
  assert.equal(count(at("frontbays"), "unverified"), 10);
  for (const phase of ["test", "insert", "fabric", "run", "fault"]) {
    assert.equal(count(at(phase), "verified"), 10, phase);
  }
  assert.equal(count(at("service"), "verified"), 8);
  assert.equal(count(at("service"), "open"), 2);
  assert.equal(count(at("returned"), "verified"), 8);
  assert.equal(count(at("returned"), "remade"), 2);
  const ringed = A.connections
    .filter((c) => mateState(c.id, new Set(at("returned").matedConnections), new Set(at("returned").unverifiedMates), true) === "remade")
    .map((c) => c.id)
    .sort();
  assert.deepEqual(ringed, ["fluid-bay-left", "mate-bay-left"]);
  // With no trace (the anatomy and catalog pages) a made mate is just made.
  assert.equal(mateState("mate-bay-left", new Set(["mate-bay-left"]), undefined, false), "verified");
  assert.equal(mateState("mate-bay-left", undefined, undefined, false), "open");
});

test("on the failure trace the short-seated bay has no ghost until it is home, then two ringed mates", () => {
  const by = (phase: string) => FX.moduleNotSeated.find((s) => s.phase === phase)!;
  assert.equal(ghostPaths(A, by("check-fails").cfGhosts).filter((p) => p.module === "bay-right").length, 0);
  const reseat = by("reseat");
  assert.equal(ghostPaths(A, reseat.cfGhosts).filter((p) => p.module === "bay-right").length, 4);
  assert.deepEqual([...reseat.unverifiedMates].sort(), ["fluid-bay-right", "mate-bay-right"]);
  const label = disturbedLabel(A, reseat.cfGhostsDisturbed, 0)!;
  const bay = A.regions.find((r) => r.id === "bay-right")!;
  assert.ok(label.y > bay.y + bay.h && label.y < BOX.y1, String(label.y));
  assert.deepEqual(by("retest").unverifiedMates, []);
});
