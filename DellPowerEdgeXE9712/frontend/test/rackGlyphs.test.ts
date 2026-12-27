// DCI-146: the layout behind RackView's gate layers (branch rungs, GPU pips,
// domain seal). Run with `npm test` (node --test). The steps and the anatomy
// geometry are saved from the backend and kept current by
// backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  BRANCHES,
  branchRungs,
  domainSeal,
  drawnTrays,
  gpuPips,
  restSpan,
} from "../src/rackGlyphs.ts";
import type { GateAnatomy, GateState } from "../src/rackGlyphs.ts";

type Step = GateState & { step: number; phase: string };
const FX = JSON.parse(
  readFileSync(new URL("./fixtures/gate.json", import.meta.url), "utf8"),
) as { anatomy: GateAnatomy; nominal: Step[]; coolantFault: Step[] };
const A = FX.anatomy;

const count = (rungs: { state: string }[], state: string) =>
  rungs.filter((r) => r.state === state).length;
const lit = (s: GateState) => gpuPips(s, A).filter((p) => p.lit);
const region = (id: string) => A.regions.find((r) => r.id === id)!;

test("the anatomy draws four trays, and the ladder has 18 rungs", () => {
  assert.deepEqual(drawnTrays(A), ["t1", "t2", "t3", "t4"]);
  const rungs = branchRungs(FX.nominal[0], A);
  assert.equal(rungs.length, BRANCHES);
  assert.deepEqual(rungs.map((r) => r.branch), Array.from({ length: 18 }, (_, i) => i + 1));
  assert.deepEqual(rungs.slice(0, 4).map((r) => r.drawnTray), ["t1", "t2", "t3", "t4"]);
  assert.ok(rungs.slice(4).every((r) => r.drawnTray === null));
});

test("nominal: the rungs go from hollow to filled at the coolant step", () => {
  assert.equal(count(branchRungs(FX.nominal[1], A), "unverified"), 18);
  assert.equal(count(branchRungs(FX.nominal[2], A), "verified"), 18);
});

test("nominal step 3: 18 filled rungs, no lit pip, open seal", () => {
  const s = FX.nominal[3];
  assert.equal(count(branchRungs(s, A), "verified"), 18);
  assert.equal(lit(s).length, 0);
  const seal = domainSeal(s, A);
  assert.equal(seal.closed, false);
  assert.equal(seal.label, "0 in the domain");
});

test("nominal step 6: 16 lit drawn pips, closed seal", () => {
  const s = FX.nominal[6];
  assert.equal(gpuPips(s, A).length, 16);
  assert.equal(lit(s).length, 16);
  const seal = domainSeal(s, A);
  assert.equal(seal.closed, true);
  assert.equal(seal.label, "72 GPUs, one domain");
});

test("coolant-fault step 3: t3's rung faulted, 17 verified, no pip", () => {
  const s = FX.coolantFault[3];
  const rungs = branchRungs(s, A);
  assert.equal(count(rungs, "verified"), 17);
  assert.deepEqual(rungs.filter((r) => r.state === "faulted").map((r) => r.drawnTray), ["t3"]);
  assert.equal(count(rungs, "unverified"), 0);
  assert.equal(lit(s).length, 0);
});

test("coolant-fault step 12: 12 lit drawn pips, t3 dark, open seal at 0", () => {
  const s = FX.coolantFault[12];
  assert.equal(s.gpusPowered, 68);
  assert.equal(lit(s).length, 12);
  assert.ok(gpuPips(s, A).filter((p) => p.tray === "t3").every((p) => !p.lit));
  const rungs = branchRungs(s, A);
  assert.equal(rungs.find((r) => r.drawnTray === "t3")!.state, "faulted");
  assert.equal(count(rungs, "verified"), 17);
  const seal = domainSeal(s, A);
  assert.equal(seal.closed, false);
  assert.equal(seal.label, "0 in the domain");
});

test("every step of both traces lays out, and lit pips never outrun verified rungs", () => {
  for (const s of [...FX.nominal, ...FX.coolantFault]) {
    const rungs = branchRungs(s, A);
    assert.equal(count(rungs, "verified"), s.branchesVerified);
    const verifiedDrawn = rungs.filter((r) => r.drawnTray && r.state === "verified").length;
    assert.ok(lit(s).length <= 4 * verifiedDrawn);
    const perTray = new Map<string, number>();
    for (const p of lit(s)) perTray.set(p.tray, (perTray.get(p.tray) ?? 0) + 1);
    for (const n of perTray.values()) assert.equal(n, 4);
    assert.equal(domainSeal(s, A).closed, s.gpusInDomain === 72);
  }
});

test("the seal throws for a domain that is neither 0 nor 72", () => {
  for (const n of [68, 36, 1, 71, 73]) {
    assert.throws(() => domainSeal({ ...FX.nominal[6], gpusInDomain: n }, A), /seal draws 0 or 72/);
  }
});

test("the helper throws when GPUs are powered behind no verified branch", () => {
  assert.throws(
    () => gpuPips({ ...FX.nominal[1], gpusPowered: 72 }, A),
    /powered behind 0 verified/,
  );
  assert.throws(
    () => branchRungs({ ...FX.coolantFault[12], branchesVerified: 18 }, A),
    /only 17 are not faulted/,
  );
});

test("geometry: rungs sit on the manifold beside their trays, pips inside theirs, the seal over both switch blocks", () => {
  const m = region("manifold");
  const rungs = branchRungs(FX.nominal[6], A);
  for (const r of rungs) {
    assert.ok(r.x > m.x && r.x < m.x + m.w);
    assert.ok(r.y > m.y && r.y < m.y + m.h);
  }
  for (const r of rungs.slice(0, 4)) {
    const g = region(`gpu-${r.drawnTray}`);
    assert.equal(r.y, g.y + g.h / 2);
  }
  const span = restSpan(A);
  const rest = rungs.slice(4);
  assert.ok(rest.every((r) => r.y > span.y0 && r.y < span.y1));
  const gaps = rest.slice(1).map((r, i) => r.y - rest[i].y);
  assert.ok(gaps.every((g) => Math.abs(g - gaps[0]) < 1e-9 && g > 0));
  for (const p of gpuPips(FX.nominal[6], A)) {
    const g = region(`gpu-${p.tray}`);
    assert.ok(p.x > g.x && p.x < g.x + g.w && p.y > g.y && p.y < g.y + g.h);
  }
  const seal = domainSeal(FX.nominal[6], A);
  const a = region("nvswitch-a");
  const b = region("nvswitch-b");
  assert.equal(seal.x0, a.x);
  assert.equal(seal.x1, b.x + b.w);
  assert.equal(seal.y, a.y);
});
