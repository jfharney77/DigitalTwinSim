// DCI-326: the chunk layout behind the shelves. Run with `npm test`.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  CHUNKS,
  NODES,
  SHELF_SLOTS,
  chunksOn,
  copiesHeld,
  count,
  rebuildMoves,
  shelfFor,
  shelfWords,
  singleCount,
  spareWords,
} from "../src/chunkShelf.ts";

const FAILED = "node-6";
const SURVIVORS = NODES.filter((n) => n !== FAILED);
const OTHERS = ["clients", "fabric"];

// The default trace's (phase, protectedPercent, lit nodes), as the backend
// serves them (backend/app/engine.py; pinned in backend/tests/test_engine.py).
const TRACE = [
  { phase: "off", protectedPercent: 0, activeRegions: [] },
  { phase: "cluster", protectedPercent: 0, activeRegions: [...NODES] },
  { phase: "pool", protectedPercent: 100, activeRegions: [...NODES] },
  { phase: "volumes", protectedPercent: 100, activeRegions: [...NODES, ...OTHERS] },
  { phase: "io", protectedPercent: 100, activeRegions: [...NODES, ...OTHERS] },
  { phase: "failure", protectedPercent: 68, activeRegions: [...SURVIVORS, ...OTHERS] },
  { phase: "rebuild", protectedPercent: 89, activeRegions: [...SURVIVORS, ...OTHERS] },
  { phase: "rebalanced", protectedPercent: 100, activeRegions: [...SURVIVORS, ...OTHERS] },
  { phase: "steady", protectedPercent: 100, activeRegions: [...SURVIVORS, ...OTHERS] },
];
const at = (phase: string) => shelfFor(TRACE.find((s) => s.phase === phase)!)!;

test("30 chunks, 60 copies, 10 on every node, 2 shared by every pair", () => {
  assert.equal(CHUNKS.length, 30);
  assert.equal(new Set(CHUNKS.map((c) => c.id)).size, 30);
  for (const n of NODES) assert.equal(chunksOn(n).length, 10);
  for (let a = 0; a < NODES.length; a++) {
    for (let b = a + 1; b < NODES.length; b++) {
      const shared = CHUNKS.filter((c) => c.nodes.includes(NODES[a]) && c.nodes.includes(NODES[b]));
      assert.equal(shared.length, 2);
    }
  }
});

test("single-copy chunks come from the trace's protection figure", () => {
  assert.equal(singleCount(100), 0);
  assert.equal(singleCount(68), 10);
  assert.equal(singleCount(89), 3);
  // The layout's own share is 2/6 of chunks, 66.7% protected. The engine says
  // 68%. Both round to 10 of 30, and this pins that they do.
  assert.equal(singleCount(100 - 100 / 3), 10);
  assert.equal(CHUNKS.filter((c) => c.nodes.includes(FAILED)).length, 10);
});

test("the rebuild is a regular tournament on the five survivors", () => {
  const moves = rebuildMoves(SURVIVORS, FAILED);
  assert.equal(moves.length, 10);
  const pairs = new Set(moves.map((m) => [m.from, m.to].sort().join("|")));
  assert.equal(pairs.size, 10); // each survivor pair once, so no pair both ways
  for (const n of SURVIVORS) {
    assert.equal(moves.filter((m) => m.from === n).length, 2);
    assert.equal(moves.filter((m) => m.to === n).length, 2);
  }
  // Every moved chunk is one the sender shared with the dead node, each once,
  // and it never lands on a node that already holds it.
  assert.equal(new Set(moves.map((m) => m.chunk)).size, 10);
  for (const m of moves) {
    const chunk = CHUNKS.find((c) => c.id === m.chunk)!;
    assert.deepEqual([...chunk.nodes].sort(), [m.from, FAILED].sort());
    assert.ok(!chunk.nodes.includes(m.to));
  }
  // Finishing order: every sender's first move before anyone's second.
  assert.deepEqual(new Set(moves.slice(0, 5).map((m) => m.from)).size, 5);
});

test("no shelves before the pool, empty shelves before the volumes", () => {
  assert.equal(shelfFor(TRACE[0]), null);
  assert.equal(shelfFor(TRACE[1]), null);
  const pool = at("pool");
  for (const n of NODES) assert.equal(count(pool.slots[n], "empty"), SHELF_SLOTS);
});

test("rings equal the trace's single-copy count at every step", () => {
  for (const step of TRACE) {
    const shelves = shelfFor(step);
    if (!shelves) continue;
    const rings = NODES.reduce((sum, n) => sum + count(shelves.slots[n], "only"), 0);
    assert.equal(rings, singleCount(step.protectedPercent), step.phase);
    assert.equal(shelves.single, rings);
  }
});

test("healthy: 10 of 12 slots on every node", () => {
  for (const phase of ["volumes", "io"]) {
    const s = at(phase);
    assert.equal(s.failed, null);
    for (const n of NODES) {
      assert.equal(count(s.slots[n], "copy"), 10);
      assert.equal(count(s.slots[n], "empty"), 2);
    }
  }
});

test("failure: ten copies lost, two only-copies on every survivor, nothing in flight", () => {
  const s = at("failure");
  assert.equal(s.failed, FAILED);
  assert.equal(count(s.slots[FAILED], "lost"), 10);
  for (const n of SURVIVORS) {
    assert.equal(count(s.slots[n], "only"), 2);
    assert.equal(count(s.slots[n], "copy"), 8);
    assert.equal(count(s.slots[n], "incoming"), 0);
    assert.equal(count(s.slots[n], "empty"), 2);
  }
  assert.equal(s.rebuilding, false);
  assert.equal(s.finished, 0);
});

test("rebuild at 89%: 7 moves landed, 3 in flight, every survivor has finished one", () => {
  const s = at("rebuild");
  assert.equal(s.rebuilding, true);
  assert.equal(s.finished, 7);
  assert.equal(s.moves.length - s.finished, 3);
  const done = s.moves.slice(0, s.finished);
  for (const n of SURVIVORS) assert.ok(done.some((m) => m.from === n), n);
  const total = (state: Parameters<typeof count>[1]) =>
    SURVIVORS.reduce((sum, n) => sum + count(s.slots[n], state), 0);
  assert.equal(total("rebuilt"), 7);
  assert.equal(total("incoming"), 3);
  assert.equal(total("only"), 3);
  assert.equal(count(s.slots[FAILED], "lost"), 10);
  for (const n of SURVIVORS) assert.equal(count(s.slots[n], "empty"), 0);
});

test("healed: 12 of 12 on every survivor, no ring and no hatch", () => {
  for (const phase of ["rebalanced", "steady"]) {
    const s = at(phase);
    for (const n of SURVIVORS) {
      assert.equal(copiesHeld(s.slots[n]), 12);
      assert.equal(count(s.slots[n], "rebuilt"), 2);
    }
    for (const n of NODES) {
      assert.equal(count(s.slots[n], "only"), 0);
      assert.equal(count(s.slots[n], "lost"), 0);
      assert.equal(count(s.slots[n], "incoming"), 0);
    }
    assert.equal(count(s.slots[FAILED], "empty"), SHELF_SLOTS);
  }
});

test("after the moves every chunk has two copies on two live nodes", () => {
  const holders = new Map<string, Set<string>>();
  for (const c of CHUNKS) holders.set(c.id, new Set(c.nodes.filter((n) => n !== FAILED)));
  for (const m of rebuildMoves(SURVIVORS, FAILED)) holders.get(m.chunk)!.add(m.to);
  for (const set of holders.values()) assert.equal(set.size, 2);
});

test("a step the layout does not model falls back to full shelves", () => {
  // Two nodes dark (the second-node scenario): no rings are invented.
  const s = shelfFor({
    phase: "failure",
    protectedPercent: 50,
    activeRegions: NODES.slice(0, 4),
  })!;
  assert.equal(s.failed, null);
  for (const n of NODES) assert.equal(count(s.slots[n], "copy"), 10);
});

test("words for a screen reader and for the spare bar", () => {
  assert.equal(shelfWords(at("io").slots["node-1"]), "holds 10 copies in 12 slots");
  assert.equal(
    shelfWords(at("failure").slots["node-1"]),
    "holds 10 copies in 12 slots, 2 of them the only copy",
  );
  assert.equal(shelfWords(at("failure").slots[FAILED]), "offline, its 10 copies lost");
  assert.match(shelfWords(at("rebuild").slots["node-1"]), /^holds 1[01] copies in 12 slots/);
  assert.equal(shelfWords(at("steady").slots["node-3"]), "holds 12 copies in 12 slots");
  assert.equal(
    spareWords(),
    "Free before the failure: 2 of 12 slots on every node (1/6). One node's 10 copies " +
      "spread over the other 5 take 2 slots each, so a pool more than 83.3% full could not have healed.",
  );
});
