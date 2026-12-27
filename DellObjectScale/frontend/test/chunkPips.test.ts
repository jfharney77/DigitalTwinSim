// DCI-121: where ChunkOverlay draws the chunk. Run with `npm test`
// (node --test). The trace and the node columns are saved from the backend
// and kept current by backend/tests/test_frontend_fixture.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  BADGE_SIZE,
  CAPTION_COLOR,
  CAPTION_SIZE,
  MOVE_COLOR,
  PANEL_COLOR,
  captionLines,
  chunkCaptions,
  contrast,
  nodeColumns,
  nodeNotes,
  pipLayout,
  textWidth,
} from "../src/chunkPips.ts";
import type { ObjectRegion, ObjectState } from "../src/types.ts";

const FX = JSON.parse(
  readFileSync(new URL("./fixtures/trace.json", import.meta.url), "utf8"),
) as { width: number; height: number; regions: ObjectRegion[]; trace: ObjectState[] };
const { regions, trace } = FX;
const cols = nodeColumns(regions);
const at = (step: number) => pipLayout(trace[step], regions);
const range = (a: number, b: number) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
const SEALED = trace.filter((s) => s.chunksSealed > 0);

test("the fixture is the twelve-step trace on sixteen node columns", () => {
  assert.equal(trace.length, 12);
  assert.deepEqual([...cols.keys()], range(1, 16));
  assert.deepEqual(SEALED.map((s) => s.step), range(4, 11));
});

test("step 1: three copy bars on n1 to n3 and no pips", () => {
  const l = at(1);
  assert.deepEqual(l.copies.map((c) => c.node), [1, 2, 3]);
  assert.equal(l.copies.length, trace[1].mirrorCopies);
  assert.equal(l.pips.length, 0);
  assert.equal(l.rings.length, 0);
  assert.equal(l.arcs.length, 0);
  for (const step of [2, 3]) assert.deepEqual(at(step).copies.map((c) => c.node), [1, 2, 3]);
  // Nothing is drawn on an empty bucket, and no copy bar once the chunk is sealed.
  assert.equal(at(0).copies.length + at(0).pips.length, 0);
  for (const s of SEALED) assert.equal(at(s.step).copies.length, 0, `step ${s.step}`);
});

test("step 4: sixteen pips, every one of n1 to n8 doubled, n9 to n16 hollow", () => {
  const l = at(4);
  assert.equal(l.pips.length, 16);
  assert.deepEqual([...l.doubled].sort((a, b) => a - b), range(1, 8));
  assert.deepEqual(l.rings.map((r) => r.count), Array(8).fill(2));
  assert.deepEqual(l.hollow, range(9, 16).map((n) => `dn-${n}`));
  for (const n of range(1, 8)) assert.equal(l.joined(n), true);
  for (const n of range(9, 16)) assert.equal(l.joined(n), false);
  // Twelve data pips, four coding, and the coding ones are the last four.
  assert.deepEqual(l.pips.filter((p) => p.kind === "coding").map((p) => p.fragment), [13, 14, 15, 16]);
  assert.equal(l.pips.filter((p) => p.kind === "data").length, 12);
  assert.equal(l.arcs.length, 0);
});

test("steps 4 to 8 keep two pips and a ring on each of n1 to n8 and say any 2 nodes may fail", () => {
  for (const step of range(4, 8)) {
    const l = at(step);
    for (const node of l.nodes) {
      assert.equal(node.pips.length, node.node <= 8 ? 2 : 0, `step ${step} n${node.node}`);
      assert.equal(node.joined, node.node <= 8);
    }
    assert.equal(l.rings.length, 8);
    assert.equal(chunkCaptions(trace[step], regions).tolerance, "any 2 nodes may fail");
    assert.equal(chunkCaptions(trace[step], regions).tolerance, `any ${trace[step].nodeLossesTolerated} nodes may fail`);
    assert.equal(chunkCaptions(trace[step], regions).joins, "n9 to n16 join at rebalance");
  }
});

test("step 9: sixteen pips one per node, no doubled node, eight arcs from n(i) to n(i + 8)", () => {
  const l = at(9);
  assert.equal(l.pips.length, 16);
  for (const node of l.nodes) assert.equal(node.pips.length, 1);
  assert.equal(l.doubled.size, 0);
  assert.equal(l.rings.length, 0);
  assert.deepEqual(l.hollow, []);
  assert.equal(l.arcs.length, 8);
  assert.deepEqual(l.arcs.map((a) => a.from), range(1, 8));
  for (const a of l.arcs) {
    assert.equal(a.to, a.from + 8);
    // The arc leaves the slot above the fragment that stayed and lands on the pip.
    const stayed = l.nodes[a.from - 1].pips[0];
    assert.ok(a.left.y < stayed.y && Math.abs(a.left.x - stayed.x) < 1e-9);
    const landed = l.pips.find((p) => p.fragment === a.fragment)!;
    assert.equal(landed.node, a.to);
    assert.equal(landed.moved, true);
    assert.ok(Math.abs(a.x2 - (landed.x + landed.w / 2)) < 1e-9);
  }
  assert.equal(l.pips.filter((p) => p.moved).length, 8);
  // The slots the arcs leave are where step 8 drew the second pip.
  const before = at(8);
  for (const a of l.arcs) {
    const was = before.pips.find((p) => p.fragment === a.fragment)!;
    assert.equal(was.node, a.from);
    assert.ok(Math.abs(was.x - a.left.x) < 1e-9 && Math.abs(was.y - a.left.y) < 1e-9);
  }
  const c = chunkCaptions(trace[9], regions);
  assert.equal(c.tolerance, "any 4 nodes may fail");
  assert.equal(c.joins, null);
  assert.equal(c.move, "half the fragments move, no key changes: 30,000,000 moved, 0 keys changed");
  assert.equal(c.chunk, "one chunk of 3,750,000, 16 fragments");
});

test("step 10: one pip per node, no ring, no arc, any 4 nodes may fail", () => {
  const l = at(10);
  for (const node of l.nodes) assert.equal(node.pips.length, 1);
  assert.equal(l.rings.length + l.arcs.length, 0);
  assert.equal(l.pips.some((p) => p.moved), false);
  const c = chunkCaptions(trace[10], regions);
  assert.equal(c.tolerance, "any 4 nodes may fail");
  assert.equal(c.move, null);
});

test("on every sealed step sixteen pips are drawn, each in the column the engine names", () => {
  for (const s of SEALED) {
    const l = pipLayout(s, regions);
    assert.equal(l.pips.length, 16, `step ${s.step}`);
    assert.equal(l.pips.length, s.fragmentsStored / s.chunksSealed, `step ${s.step}`);
    for (const p of l.pips) {
      assert.equal(p.node, s.sampleChunk.fragmentNodes[p.fragment - 1]);
      const col = cols.get(p.node)!;
      assert.ok(p.x >= col.x && p.x + p.w <= col.x + col.w, `step ${s.step} pip ${p.fragment} x`);
    }
    // The picture agrees with the trace's tolerance: 4 coding fragments over
    // the most pips in one column.
    const most = Math.max(...l.nodes.map((n) => n.pips.length));
    assert.equal(Math.floor(4 / most), s.nodeLossesTolerated, `step ${s.step}`);
  }
});

test("every mark stays inside its column and nothing overlaps, on all steps", () => {
  const inside = (r: { x: number; y: number; w: number; h: number }, node: number, what: string) => {
    const col = cols.get(node)!;
    assert.ok(r.x >= col.x && r.x + r.w <= col.x + col.w, `${what}: x`);
    assert.ok(r.y >= col.y && r.y + r.h <= col.y + col.h, `${what}: y`);
  };
  for (const s of trace) {
    const l = pipLayout(s, regions);
    for (const p of l.pips) inside(p, p.node, `step ${s.step} pip ${p.fragment}`);
    for (const c of l.copies) inside(c, c.node, `step ${s.step} copy n${c.node}`);
    for (const r of l.rings) {
      inside(r, r.node, `step ${s.step} ring n${r.node}`);
      // The badge sits above the ring and below the column's own label.
      const col = cols.get(r.node)!;
      assert.ok(r.badgeY < r.y && r.badgeY - BADGE_SIZE > col.y + 3.2, `step ${s.step} badge n${r.node}`);
    }
    for (const a of l.arcs) {
      inside(a.left, a.from, `step ${s.step} left slot n${a.from}`);
      // The curve's highest point stays in the node row, under the labels.
      const col = cols.get(a.from)!;
      const peak = (a.y1 + 2 * a.cy + a.y2) / 4;
      assert.ok(peak > col.y + 3.2 && peak < col.y + col.h, `step ${s.step} arc peak`);
    }
    for (const node of l.nodes) {
      const ys = node.pips.map((p) => p.y).sort((a, b) => a - b);
      for (let i = 1; i < ys.length; i++) assert.ok(ys[i] - ys[i - 1] >= node.pips[0].h, "pips overlap");
    }
  }
});

test("the captions fit under the node row and do not run into each other", () => {
  const first = cols.get(1)!;
  const last = cols.get(16)!;
  for (const s of trace) {
    const lines = captionLines(s, regions);
    for (const l of lines) {
      assert.ok(l.y > first.y + first.h + CAPTION_SIZE, `step ${s.step} ${l.id} clears the row`);
      assert.ok(l.y < FX.height + 2, `step ${s.step} ${l.id} stays in the panel`);
      assert.ok(l.x + textWidth(l.text) <= last.x + last.w + 0.01, `step ${s.step} ${l.id} fits: ${l.text}`);
    }
    // Two captions on one row never touch.
    for (const a of lines) {
      for (const b of lines) {
        if (a === b || a.y !== b.y || a.x > b.x) continue;
        assert.ok(a.x + textWidth(a.text) + 1 <= b.x, `step ${s.step}: ${a.id} runs into ${b.id}`);
      }
    }
    assert.equal(new Set(lines.map((l) => `${l.x},${l.y}`)).size, lines.length);
  }
  assert.deepEqual(captionLines(trace[0], regions).map((l) => l.id), ["joins"]);
  assert.deepEqual(captionLines(trace[9], regions).map((l) => l.id), ["chunk", "move"]);
});

test("the caption says one chunk stands for the rest, with the trace's count", () => {
  assert.equal(chunkCaptions(trace[1], regions).chunk, "one open chunk, 3 whole copies");
  assert.equal(chunkCaptions(trace[4], regions).chunk, "the first sealed chunk, 16 fragments");
  for (const step of range(5, 10)) {
    assert.equal(chunkCaptions(trace[step], regions).chunk, "one chunk of 3,750,000, 16 fragments");
  }
  assert.equal(chunkCaptions(trace[0], regions).chunk, null);
  assert.equal(chunkCaptions(trace[0], regions).tolerance, null);
});

test("the namespace band is the same at steps 8 and 9, and no key changes", () => {
  const band = (s: ObjectState) => s.activeRegions.includes("namespace");
  assert.equal(band(trace[8]), band(trace[9]));
  assert.equal(band(trace[9]), false);
  assert.equal(trace[9].keysChanged, 0);
  // The overlay draws on node columns only.
  const ns = regions.find((r) => r.id === "namespace")!;
  for (const p of at(9).pips) assert.ok(p.y > ns.y + ns.h);
});

test("the accessible notes name what each node holds", () => {
  assert.equal(nodeNotes(trace[4], regions)["dn-3"], "data fragments 3 and 11");
  assert.equal(nodeNotes(trace[4], regions)["dn-5"], "data fragment 5 and coding fragment 13");
  assert.equal(nodeNotes(trace[4], regions)["dn-9"], "not in the cluster yet");
  assert.equal(nodeNotes(trace[1], regions)["dn-2"], "one whole copy of the open chunk");
  assert.equal(nodeNotes(trace[1], regions)["dn-4"], undefined);
  assert.equal(nodeNotes(trace[9], regions)["dn-11"], "data fragment 11 and moved here from node 3 on this step");
  assert.equal(nodeNotes(trace[10], regions)["dn-13"], "coding fragment 13");
});

test("the pip, copy, badge, arc and caption colours stand off what is under them", () => {
  const palette = JSON.parse(
    readFileSync(
      new URL("../../../packages/twin-ui/src/components/legend/palette.json", import.meta.url),
      "utf8",
    ),
  ) as { kinds: Record<string, string>; families: Record<string, Record<string, string>> };
  const node = palette.families[palette.kinds.datanode];
  const chunk = palette.families[palette.kinds.erasure];
  for (const under of [node.fill, node.activeFill]) {
    // Graphics need 3:1 (WCAG 1.4.11); the ×2 badge is text and needs 4.5:1.
    assert.ok(contrast(node.text, under) >= 4.5, `pip and badge on ${under}`);
    assert.ok(contrast(chunk.text, under) >= 3, `copy bar on ${under}`);
    assert.ok(contrast(MOVE_COLOR, under) >= 3, `arc on ${under}`);
  }
  assert.ok(contrast(CAPTION_COLOR, PANEL_COLOR) >= 4.5, "caption on the panel");
});
