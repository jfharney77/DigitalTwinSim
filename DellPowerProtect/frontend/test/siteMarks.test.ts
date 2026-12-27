// DCI-391: which hops light, the stack and the lock, on the engine's own trace
// (test/fixtures/trace.json is simulate() without its prose; anatomy.json is
// the served anatomy). The last test holds the plain drawing byte-for-byte.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  HOPS,
  flowSummary,
  hopSegments,
  hopTitle,
  hopsLit,
  locked,
  stack,
  vaultHasCopy,
} from "../src/siteMarks.ts";
import type { FlowPhase } from "../src/siteMarks.ts";
import { loadRenderer } from "./renderSiteView.mjs";

const read = (name: string) =>
  JSON.parse(readFileSync(new URL(`./fixtures/${name}`, import.meta.url), "utf8"));
const anatomy = read("anatomy.json");
const trace: { phase: FlowPhase; activeRegions: string[]; logicalTb: number; storedTb: number }[] =
  read("trace.json");
const at = (phase: FlowPhase) => trace.find((s) => s.phase === phase)!;
const lit = (phase: FlowPhase) => [...hopsLit(phase, at(phase).activeRegions)].sort();
const labelOf = (id: string) => anatomy.regions.find((r: { id: string }) => r.id === id).label;

test("every hop joins two regions the map really has", () => {
  const ids = new Set(anatomy.regions.map((r: { id: string }) => r.id));
  for (const hop of HOPS) {
    assert.ok(ids.has(hop.from) && ids.has(hop.to), hop.id);
    if (hop.via) assert.ok(ids.has(hop.via), hop.id);
  }
});

test("the hops lit on every phase of the real trace", () => {
  assert.deepEqual(
    Object.fromEntries(trace.map((s) => [s.phase, lit(s.phase)])),
    {
      idle: [],
      backup: ["backup-db", "backup-ppdm", "backup-vm"],
      dedupe: ["backup-ppdm"],
      replicate: ["replicate"],
      airgap: [],
      scan: ["scan"],
      attack: [],
      recover: ["restore", "restore-rehearse"],
      restored: [],
    },
  );
});

test("replicate lights no restore hop, and the attack lights nothing into the vault", () => {
  assert.ok(!lit("replicate").some((id) => id.startsWith("restore")));
  assert.ok(!lit("recover").includes("replicate"));
  const vault = new Set(["dd-vault", "cybersense", "recovery-host"]);
  for (const id of lit("attack")) {
    const hop = HOPS.find((h) => h.id === id)!;
    assert.ok(!vault.has(hop.to) && !vault.has(hop.from));
  }
  assert.equal(lit("attack").length, 0);
});

test("a hop needs both ends and its gap", () => {
  assert.equal(hopsLit("replicate", ["dd-prod", "dd-vault"]).size, 0);
  assert.equal(hopsLit("replicate", ["dd-prod", "gap"]).size, 0);
  assert.equal(hopsLit("replicate", ["dd-prod", "gap", "dd-vault"]).size, 1);
});

test("the stack reads 20 : 1 at the dedupe step and never leaves the bar", () => {
  assert.equal(stack(500, 25)!.ratio, "20 : 1");
  assert.equal(stack(at("dedupe").logicalTb, at("dedupe").storedTb)!.ratio, "20 : 1");
  assert.equal(stack(0, 0), null);
  assert.equal(stack(100, 20)!.ratio, "5 : 1");
  for (const s of trace) {
    const bars = stack(s.logicalTb, s.storedTb, 520);
    if (!bars) continue;
    assert.ok(bars.logical > 0 && bars.logical <= 1 && bars.stored <= bars.logical);
  }
  assert.equal(stack(520, 26, 520)!.logical, 1);
  assert.equal(stack(5000, 26, 520)!.logical, 1);
  // A vault that is partly synced: the kept bar alone, no ratio.
  assert.deepEqual(stack(null, 26, 520), { logical: 0, stored: 0.05, ratio: "" });
});

test("the lock arms at airgap and stays; the vault has a copy from replicate", () => {
  const phases = trace.map((s) => s.phase);
  assert.deepEqual(phases.filter((p) => locked(p)), ["airgap", "scan", "attack", "recover", "restored"]);
  assert.deepEqual(phases.filter((p) => !vaultHasCopy(p)), ["idle", "backup", "dedupe"]);
});

test("hops run between facing edges, and the gap hop breaks when closed", () => {
  const hop = (id: string) => HOPS.find((h) => h.id === id)!;
  // VMs & apps (x 1..17, y 6..20) to production Data Domain (x 20..42).
  assert.deepEqual(hopSegments(hop("backup-vm"), anatomy.regions, true), [
    { x1: 17, y1: 13, x2: 20, y2: 13 },
  ]);
  const open = hopSegments(hop("replicate"), anatomy.regions, true)!;
  assert.equal(open.length, 1);
  assert.deepEqual([open[0].x1, open[0].x2], [42, 58]);
  const closed = hopSegments(hop("replicate"), anatomy.regions, false)!;
  assert.equal(closed.length, 2);
  assert.deepEqual([closed[0].x1, closed[0].x2, closed[1].x1, closed[1].x2], [42, 48.5, 51.5, 58]);
  // The restore runs the other way, in its own lane of the gap.
  const back = hopSegments(hop("restore"), anatomy.regions, true)!;
  assert.deepEqual([back[0].x1, back[0].x2], [58, 42]);
  assert.notEqual(back[0].y1, open[0].y1);
  const gap = anatomy.regions.find((r: { id: string }) => r.id === "gap");
  for (const y of [open[0].y1, back[0].y1]) assert.ok(y > gap.y + 4 && y < gap.y + gap.h - 4);
  assert.equal(hopSegments(hop("scan"), [], true), null);
});

test("titles and the screen-reader line name what moves", () => {
  assert.equal(
    hopTitle(HOPS[0], labelOf),
    "Backup: VMs & apps to Data Domain — production",
  );
  assert.equal(
    flowSummary("replicate", at("replicate").activeRegions, labelOf),
    "Data moving: Data Domain — production to Data Domain — vault, across the open air gap.",
  );
  assert.equal(
    flowSummary("attack", at("attack").activeRegions, labelOf),
    "No data is moving on the map. The air gap is closed. The vault copy is under Retention Lock.",
  );
});

test("with no trace props SiteView draws exactly what it drew before", async () => {
  const render = await loadRenderer();
  const props = { anatomy, active: new Set(["dd-prod", "gap", "dd-vault"]), selected: "gap" };
  const before = readFileSync(new URL("./fixtures/siteview_plain.svg", import.meta.url), "utf8");
  assert.equal(render(props), before);
  // And with them, the marks are there and stay inside the appliance.
  const dedupe = at("dedupe");
  const drawn = render({
    anatomy,
    active: new Set(dedupe.activeRegions),
    phase: "dedupe",
    logicalTb: dedupe.logicalTb,
    storedTb: dedupe.storedTb,
    maxLogicalTb: 520,
  });
  assert.ok(drawn.includes("20 : 1 in this story"));
  assert.ok(drawn.includes('data-hop="backup-ppdm"') && !drawn.includes("site-lock"));
  const prod = anatomy.regions.find((r: { id: string }) => r.id === "dd-prod");
  const stackGroup = drawn.slice(drawn.indexOf('data-stack="dd-prod"'));
  const ys = [...stackGroup.slice(0, stackGroup.indexOf("</g>")).matchAll(/ y="([0-9.]+)"/g)].map((m) => Number(m[1]));
  assert.ok(ys.length >= 5);
  for (const y of ys) assert.ok(y > prod.y + 2.5 + 4 && y < prod.y + 2.5 + prod.h, String(y));
  const sealed = render({ anatomy, active: new Set(["dd-vault"]), phase: "airgap", logicalTb: 500, storedTb: 25 });
  assert.ok(sealed.includes("site-lock") && sealed.includes(">locked<"));
});
