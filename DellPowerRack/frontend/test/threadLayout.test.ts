// DCI-151: the geometry of RackView's factory threads and the arithmetic of
// its ledger chips. Run with `npm test` (node --test). The fixture is a slim
// copy of the anatomy and the delivery trace, kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  inRackOnSiteText,
  ledgerText,
  madeOnSiteIds,
  rackLedger,
  threadPath,
} from "../src/threadLayout.ts";
import type { LayoutConnection, LayoutRegion } from "../src/threadLayout.ts";

interface Step {
  step: number;
  phase: string;
  location: string;
  madeConnections: string[];
  connectionsMadeAtFactory: number;
  connectionsMadeOnSite: number;
  inRackConnectionsMadeOnSite: number;
  racksValidated: number;
}

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/delivery.json", import.meta.url), "utf8"),
) as {
  width: number;
  height: number;
  regions: LayoutRegion[];
  connections: LayoutConnection[];
  trace: Step[];
};

const internal = FX.connections.filter((c) => c.scope === "internal");
const byId = new Map(FX.regions.map((r) => [r.id, r]));
const ledgerAt = (i: number) =>
  rackLedger(FX.connections, FX.regions, new Set(FX.trace[i].madeConnections), madeOnSiteIds(FX.trace, i));
const pairs = (i: number) => ledgerAt(i).map((r) => [r.factory, r.siteMade]);

test("there are 70 internal threads and each has a path", () => {
  assert.equal(internal.length, 70);
  for (const c of internal) assert.ok(threadPath(c, FX.regions), c.id);
});

test("every point of every thread is inside the map", () => {
  for (const c of internal) {
    const p = threadPath(c, FX.regions)!;
    for (const pt of p.points) {
      assert.ok(pt.x >= 0 && pt.x <= FX.width, `${c.id} x ${pt.x}`);
      assert.ok(pt.y >= 0 && pt.y <= FX.height, `${c.id} y ${pt.y}`);
    }
    assert.deepEqual({ x: p.x1, y: p.y1 }, p.points[0]);
    assert.deepEqual({ x: p.x2, y: p.y2 }, p.points[p.points.length - 1]);
  }
});

test("a thread starts on its source's edge and ends on its target's edge", () => {
  const onEdge = (r: LayoutRegion, x: number, y: number) => {
    const inX = x >= r.x - 1e-6 && x <= r.x + r.w + 1e-6;
    const inY = y >= r.y - 1e-6 && y <= r.y + r.h + 1e-6;
    const near = (a: number, b: number) => Math.abs(a - b) < 1e-6;
    return inX && inY && (near(x, r.x) || near(x, r.x + r.w) || near(y, r.y) || near(y, r.y + r.h));
  };
  for (const c of internal) {
    const p = threadPath(c, FX.regions)!;
    assert.ok(onEdge(byId.get(c.source)!, p.x1, p.y1), `${c.id} source`);
    assert.ok(onEdge(byId.get(c.target)!, p.x2, p.y2), `${c.id} target`);
  }
});

test("every segment of a thread is horizontal or vertical, and a thread stays in its rack's outline", () => {
  for (const c of internal) {
    const p = threadPath(c, FX.regions)!;
    const rack = byId.get(c.source)!.rack;
    const rs = FX.regions.filter((r) => r.rack === rack);
    const x0 = Math.min(...rs.map((r) => r.x));
    const x1 = Math.max(...rs.map((r) => r.x + r.w));
    const y0 = Math.min(...rs.map((r) => r.y));
    const y1 = Math.max(...rs.map((r) => r.y + r.h));
    p.points.forEach((pt, i) => {
      assert.ok(pt.x >= x0 && pt.x <= x1 && pt.y >= y0 && pt.y <= y1, `${c.id} leaves its rack`);
      if (i === 0) return;
      const prev = p.points[i - 1];
      assert.ok(prev.x === pt.x || prev.y === pt.y, `${c.id} segment ${i} is diagonal`);
    });
  }
});

test("no two threads share a whole route", () => {
  const seen = new Map<string, string>();
  for (const c of internal) {
    const key = JSON.stringify(threadPath(c, FX.regions)!.points);
    assert.ok(!seen.has(key), `${c.id} overprints ${seen.get(key)}`);
    seen.set(key, c.id);
  }
});

test("a connection with a missing end has no path", () => {
  assert.equal(
    threadPath({ id: "x", source: "nope", target: "shelf-c", medium: "power", scope: "internal" }, FX.regions),
    null,
  );
});

test("the empty set counts nothing", () => {
  const rows = rackLedger(FX.connections, FX.regions, new Set());
  assert.deepEqual(rows.map((r) => [r.factory, r.siteMade, r.inRackOnSite]), [[0, 0, 0], [0, 0, 0], [0, 0, 0]]);
  assert.deepEqual(rows.map((r) => [r.rack, r.internal, r.site]), [["compute", 20, 3], ["network", 36, 3], ["storage", 14, 2]]);
  assert.deepEqual(rows.map(ledgerText), Array(3).fill("0 made at factory · 0 on site"));
});

test("step 0 has made nothing; step 1 has made 20, 36 and 14 at the factory and none on site", () => {
  assert.deepEqual(pairs(0), [[0, 0], [0, 0], [0, 0]]);
  assert.deepEqual(pairs(1), [[20, 0], [36, 0], [14, 0]]);
  assert.equal(FX.trace[1].location, "factory");
});

test("step 7 reads 20 · 3, 36 · 3 and 14 · 2, and the hero chip reads 0", () => {
  assert.deepEqual(pairs(7), [[20, 3], [36, 3], [14, 2]]);
  assert.deepEqual(ledgerAt(7).map(ledgerText), [
    "20 made at factory · 3 on site",
    "36 made at factory · 3 on site",
    "14 made at factory · 2 on site",
  ]);
  assert.equal(inRackOnSiteText(ledgerAt(7)), "in-rack work on site: 0");
});

test("the chips sum to the engine's counters on every step", () => {
  FX.trace.forEach((s, i) => {
    const rows = ledgerAt(i);
    const sum = (f: (r: (typeof rows)[number]) => number) => rows.reduce((n, r) => n + f(r), 0);
    assert.equal(sum((r) => r.factory), s.connectionsMadeAtFactory, `factory at step ${i}`);
    assert.equal(sum((r) => r.siteMade + r.inRackOnSite), s.connectionsMadeOnSite, `site at step ${i}`);
    assert.equal(sum((r) => r.inRackOnSite), s.inRackConnectionsMadeOnSite, `in-rack at step ${i}`);
  });
  const last = ledgerAt(FX.trace.length - 1);
  assert.equal(last.reduce((n, r) => n + r.factory + r.siteMade, 0), 78);
});

test("the site figure counts up as the landings are made", () => {
  const site = FX.trace.map((_, i) => ledgerAt(i).reduce((n, r) => n + r.siteMade, 0));
  assert.deepEqual(site, [0, 0, 0, 0, 0, 3, 5, 8, 8, 8]);
});

test("an in-rack connection made on site is counted against the zero", () => {
  // A schedule that leaves one compute-rack cable for the site: it is absent
  // at the factory steps and turns up on the first step located on site.
  const late = "power:shelf-c>dev1-c";
  const firstSite = FX.trace.findIndex((s) => s.location === "site");
  const trace = FX.trace.map((s, i) => ({
    location: s.location,
    madeConnections: i < firstSite ? s.madeConnections.filter((id) => id !== late) : s.madeConnections,
  }));
  const at = trace.length - 1;
  const rows = rackLedger(FX.connections, FX.regions, new Set(trace[at].madeConnections), madeOnSiteIds(trace, at));
  assert.deepEqual(rows.map((r) => r.inRackOnSite), [1, 0, 0]);
  assert.deepEqual(rows.map((r) => r.factory), [19, 36, 14]);
  assert.equal(inRackOnSiteText(rows), "in-rack work on site: 1");
  // Before the racks reach the site the same cable is simply not made yet.
  const early = rackLedger(FX.connections, FX.regions, new Set(trace[1].madeConnections), madeOnSiteIds(trace, 1));
  assert.deepEqual(early.map((r) => [r.factory, r.inRackOnSite]), [[19, 0], [36, 0], [14, 0]]);
});

test("the default trace never puts an internal id among those made on site", () => {
  const onSite = madeOnSiteIds(FX.trace, FX.trace.length - 1);
  assert.equal(onSite.size, 8);
  for (const c of internal) assert.ok(!onSite.has(c.id), c.id);
});
