// DCI-126: the geometry and counting behind LightpathView's blast-radius
// marks. Run with `npm test` (node --test). The trace is saved from the
// engine and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  GROUPS,
  LOSS_PHASE,
  PORTS,
  SLOT_EMPTY_LIMIT_MINUTES,
  TICKS_PER_GROUP,
  bracket,
  failedSlot,
  groupBox,
  hatchLines,
  lossBars,
  marksFor,
  regionSentence,
  ringFraction,
  slotFor,
  slotLayout,
  tickLayout,
  tickPitch,
  tickStates,
  tieLine,
} from "../src/portTicks.ts";
import type { Box, MarkState } from "../src/portTicks.ts";

type Step = MarkState & { step: number; failedEls: number | null };
const FX = JSON.parse(
  readFileSync(new URL("./fixtures/marks.json", import.meta.url), "utf8"),
) as {
  regions: Record<string, Box>;
  arithmetic: Record<string, number>;
  failedEls: number;
  failedOsa: string;
  slotEmptyLimitMinutes: number;
  healthy: Step[];
  laserSourceFails: Step[];
};
const MPO = FX.regions["mpo"];
const ELS = FX.regions["els-bank"];
const CAGES = FX.regions["ghost-cages"];
const GHOST = FX.regions["ghost-trace"];
const ALL = [...FX.healthy, ...FX.laserSourceFails];
const phase = (name: string) => FX.healthy.find((s) => s.phase === name)!;
const EPS = 1e-9;

const inside = (b: Box, r: Box) =>
  b.x >= r.x - EPS && b.y >= r.y - EPS && b.x + b.w <= r.x + r.w + EPS && b.y + b.h <= r.y + r.h + EPS;
const overlap = (a: Box, b: Box) =>
  a.x < b.x + b.w - EPS && b.x < a.x + a.w - EPS && a.y < b.y + b.h - EPS && b.y < a.y + a.h - EPS;
const count = (s: Step, what: string) => tickStates(s).filter((t) => t === what).length;

test("the layout's counts are the engine's", () => {
  assert.equal(PORTS, FX.arithmetic.ports);
  assert.equal(GROUPS, FX.arithmetic.elsModules);
  assert.equal(TICKS_PER_GROUP, FX.arithmetic.portsPerEls);
  assert.equal(SLOT_EMPTY_LIMIT_MINUTES, FX.slotEmptyLimitMinutes);
});

test("144 ticks, all inside the connector box and under its label, none overlapping", () => {
  const ticks = tickLayout(MPO);
  assert.equal(ticks.length, 144);
  assert.deepEqual(ticks.map((t) => t.port), Array.from({ length: 144 }, (_, i) => i));
  for (const t of ticks) {
    assert.ok(inside(t, MPO), `tick ${t.port}`);
    assert.ok(t.y >= MPO.y + 3.4, `tick ${t.port} sits on the label`);
    assert.ok(t.w > 0.3 && t.h > 0.3, `tick ${t.port} is too small to draw`);
  }
  for (let i = 0; i < ticks.length; i++)
    for (let j = i + 1; j < ticks.length; j++)
      assert.ok(!overlap(ticks[i], ticks[j]), `ticks ${i} and ${j} overlap`);
});

test("18 groups of 8, and the space between groups is wider than between ticks", () => {
  const ticks = tickLayout(MPO);
  for (let g = 0; g < GROUPS; g++) {
    const own = ticks.filter((t) => t.group === g);
    assert.equal(own.length, 8);
    assert.deepEqual(own.map((t) => t.port), Array.from({ length: 8 }, (_, i) => 8 * g + i));
    for (const t of own) assert.ok(inside(t, groupBox(MPO, g)), `tick ${t.port}`);
  }
  // Ticks 0 and 1 are neighbours in a group; tick 3 and tick 8 face each
  // other across the gap between groups 0 and 1.
  const within = ticks[1].x - (ticks[0].x + ticks[0].w);
  const between = ticks[8].x - (ticks[3].x + ticks[3].w);
  assert.ok(between > 3 * within, `${between} against ${within}`);
});

test("18 slots inside the laser bank, none overlapping, slot k level with group k's column", () => {
  const slots = slotLayout(ELS);
  assert.equal(slots.length, 18);
  for (const s of slots) assert.ok(inside(s, ELS) && s.y >= ELS.y + 3.4, `slot ${s.index}`);
  for (let i = 0; i < 18; i++)
    for (let j = i + 1; j < 18; j++) assert.ok(!overlap(slots[i], slots[j]));
  for (let k = 0; k < 18; k++) assert.equal(slots[k].x, groupBox(MPO, k).x);
});

test("on every step the lit ticks are the ports up and the rest of the marks are the ports down", () => {
  for (const s of ALL) {
    const where = `${s.phase} (step ${s.step})`;
    assert.equal(count(s, "dark") + count(s, "crossed"), s.portsDown, where);
    assert.equal(count(s, "lit"), s.portsUp, where);
    assert.equal(count(s, "idle"), 144 - s.portsUp - s.portsDown, where);
    assert.equal(count(s, "dark"), s.darkPorts.length, where);
    assert.equal(count(s, "crossed"), s.crossedPorts.length, where);
  }
});

test("laserswap: exactly 8 dark ticks, all in one group, and that group's slot is the failed one", () => {
  const s = phase("laserswap");
  assert.equal(count(s, "dark"), 8);
  assert.equal(count(s, "crossed"), 0);
  const groups = new Set(tickLayout(MPO).filter((t) => s.darkPorts.includes(t.port)).map((t) => t.group));
  assert.deepEqual([...groups], [FX.failedEls - 1]);
  const m = marksFor(s);
  assert.equal(m.failedSlot, FX.failedEls - 1);
  assert.equal(m.failedOsa, null);
  // Nothing has been pulled yet on the happy path: the allowance is whole.
  assert.equal(m.ring, 1);
});

test("the ring is full at 0 empty minutes and gone at 30", () => {
  assert.equal(ringFraction(0), 1);
  assert.equal(ringFraction(15), 0.5);
  assert.equal(ringFraction(30), 0);
  assert.equal(ringFraction(45), 0);
  // The scenario drains it and never empties it.
  const rings = FX.laserSourceFails.map((s) => marksFor(s).ring);
  const down = FX.laserSourceFails.filter((s) => s.darkPorts.length);
  assert.ok(down.every((s) => marksFor(s).failedSlot === s.failedEls! - 1));
  assert.ok(down.every((s, i) => i === 0 || marksFor(s).ring <= marksFor(down[i - 1]).ring));
  assert.equal(Math.min(...down.map((s) => marksFor(s).ring)), 0.5);
  // Once the links are back there is no failed slot and no ring.
  assert.equal(rings[rings.length - 1], 0);
  assert.equal(marksFor(FX.laserSourceFails[FX.laserSourceFails.length - 1]).failedSlot, null);
});

test("enginefault: exactly 6 crossed ticks, one sub-assembly hatched, no slot failed", () => {
  const s = phase("enginefault");
  assert.equal(count(s, "crossed"), 6);
  assert.equal(count(s, "dark"), 0);
  const m = marksFor(s);
  assert.equal(m.failedOsa, FX.failedOsa);
  assert.equal(m.failedSlot, null);
  assert.equal(m.ring, 0);
  assert.deepEqual(
    FX.healthy.filter((x) => marksFor(x).failedOsa !== null).map((x) => x.phase),
    ["enginefault"],
  );
});

test("the bracket spans exactly cfPortsDown ticks, at the connector box's tick size", () => {
  assert.equal(bracket(0, CAGES), null);
  for (const s of ALL) {
    const b = bracket(marksFor(s).cfPortsDown, CAGES);
    if (s.cfPortsDown === 0) {
      assert.equal(b, null, s.phase);
      continue;
    }
    assert.equal(b!.ticks.length, s.cfPortsDown, s.phase);
    for (const t of b!.ticks) assert.ok(inside(t, CAGES));
    const span = b!.x2 - b!.x1;
    const tick = tickLayout(MPO)[0];
    assert.ok(Math.abs(b!.ticks[0].w - tick.w) < EPS, "same tick width as the connectors");
    assert.ok(Math.abs(span - ((s.cfPortsDown - 1) * tickPitch(CAGES) + tick.w)) < EPS);
    assert.ok(b!.y <= CAGES.y + CAGES.h);
  }
  assert.equal(phase("laserswap").cfPortsDown, 2);
  assert.equal(phase("enginefault").cfPortsDown, 2);
});

test("the 22 dB bar is 5.5 times the 4 dB bar, and only the serdes step shows them", () => {
  const bars = lossBars(4, 22, GHOST)!;
  assert.ok(Math.abs(bars.cf.w / bars.real.w - 5.5) < EPS);
  assert.equal(bars.real.x, bars.cf.x);
  assert.ok(inside(bars.cf, GHOST));
  assert.ok(bars.real.y + bars.real.h <= GHOST.y, "the short bar sits above the ghost trace");
  assert.equal(lossBars(0, 22, GHOST), null);
  assert.equal(lossBars(4, 0, GHOST), null);
  assert.equal(LOSS_PHASE, "serdes");
  assert.deepEqual(ALL.filter((s) => marksFor(s).loss).map((s) => s.phase), ["serdes"]);
  assert.deepEqual(marksFor(phase("serdes")).loss, {
    db: FX.arithmetic.electricalLossDb,
    cfDb: FX.arithmetic.cfElectricalLossDb,
  });
});

test("with nothing down the marks are only lit or idle ticks", () => {
  for (const s of ALL.filter((x) => x.portsDown === 0)) {
    const m = marksFor(s);
    assert.equal(m.failedSlot, null, s.phase);
    assert.equal(m.failedOsa, null, s.phase);
    assert.equal(m.cfPortsDown, 0, s.phase);
    assert.ok(m.states.every((t) => t === (s.portsUp ? "lit" : "idle")), s.phase);
  }
  assert.equal(failedSlot([]), null);
});

test("the tie line runs from the failed slot to its own group, outside both boxes", () => {
  const k = FX.failedEls - 1;
  const pts = tieLine(ELS, MPO, k);
  const from = groupBox(ELS, k);
  const to = groupBox(MPO, k);
  assert.deepEqual(pts[0], [from.x, from.y + from.h / 2]);
  assert.deepEqual(pts[pts.length - 1], [to.x, to.y + to.h / 2]);
  assert.ok(pts[1][0] < Math.min(ELS.x, MPO.x) && pts[1][0] === pts[2][0]);
});

test("the hatch stays inside the sub-assembly", () => {
  const osa = FX.regions[FX.failedOsa];
  const lines = hatchLines(osa, 0.9);
  assert.ok(lines.length >= 8);
  for (const [x1, y1, x2, y2] of lines) {
    for (const [x, y] of [[x1, y1], [x2, y2]]) {
      assert.ok(x >= osa.x - EPS && x <= osa.x + osa.w + EPS);
      assert.ok(y >= osa.y - EPS && y <= osa.y + osa.h + EPS);
    }
  }
});

test("each region's sentence carries the count the marks draw", () => {
  const laser = phase("laserswap");
  assert.equal(
    regionSentence("faceplate", laser),
    "8 of 144 ports dark, swap within 30 minutes of the slot standing empty",
  );
  assert.equal(regionSentence("laser", laser), "module 7 of 18 failed, 30 of 30 empty-slot minutes left");
  assert.equal(regionSentence("cages", laser), "the same fault here would take 2 ports");
  const engine = phase("enginefault");
  assert.equal(
    regionSentence("faceplate", engine),
    "6 of 144 ports down, with no faceplate repair that brings them back",
  );
  assert.equal(regionSentence("engine", engine), "failed, 6 ports down");
  assert.equal(regionSentence("laser", engine), "");
  assert.equal(regionSentence("faceplate", phase("dark")), "");
  assert.equal(regionSentence("faceplate", phase("steady")), "144 of 144 ports up");
});

test("a dark port being traced marks no laser module; the pulled module does", () => {
  assert.equal(slotFor({ phase: "porterror", darkPorts: [49] }), null);
  assert.equal(slotFor({ phase: "verdict", darkPorts: [49] }), null);
  assert.equal(slotFor({ phase: "moduleswap", darkPorts: [48, 49, 50, 51, 52, 53, 54, 55] }), 6);
  assert.equal(slotFor({ phase: "laserswap", darkPorts: [48] }), 6);
});
