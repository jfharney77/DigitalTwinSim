// DCI-326: a small chunk layout for the six drawn nodes. Pure, so it runs under
// node (test/chunkShelf.test.ts).
//
// This is a teaching layout, not PowerFlex's placement algorithm. A real pool
// spreads far more chunks with a balanced, randomised placement. The layout
// here is the smallest one in which every node holds the same number of copies
// and every pair of nodes shares the same number of chunks:
//
//   30 chunks, two for each of the 15 pairs of nodes, so 60 copies, 10 on
//   every node. Each node's shelf has 12 slots: 10 used and 2 free, the
//   1 / 6 of raw capacity a six-node pool keeps free (backend/app/capacity.py
//   reserves the same one node's worth in six).
//
// The only numbers read from the trace are `protectedPercent`, the phase and
// the lit regions. Everything drawn is derived from those.

export const CHUNK_COUNT = 30;
export const SHELF_SLOTS = 12;
export const CHUNKS_PER_PAIR = 2;

export interface Chunk {
  id: string;
  nodes: [string, string];
}

export interface Move {
  chunk: string;
  from: string;
  to: string;
}

export type SlotState = "empty" | "copy" | "lost" | "only" | "incoming" | "rebuilt";

export interface ShelfStep {
  phase: string;
  protectedPercent: number;
  activeRegions: readonly string[];
}

export interface Shelves {
  // Node id to its 12 slots, in slot order.
  slots: Record<string, SlotState[]>;
  failed: string | null;
  // Chunks with exactly one copy at this step.
  single: number;
  // The rebuild's moves, in the order they finish, and how many have finished.
  moves: Move[];
  finished: number;
  // True only while copies are in flight.
  rebuilding: boolean;
}

// Two chunks for each unordered pair of nodes, ordered by pair then index.
export function buildChunks(nodes: readonly string[]): Chunk[] {
  const out: Chunk[] = [];
  for (let a = 0; a < nodes.length; a++) {
    for (let b = a + 1; b < nodes.length; b++) {
      for (let k = 0; k < CHUNKS_PER_PAIR; k++) {
        out.push({ id: `${nodes[a]}+${nodes[b]}#${k + 1}`, nodes: [nodes[a], nodes[b]] });
      }
    }
  }
  return out;
}

export const NODES: readonly string[] = [1, 2, 3, 4, 5, 6].map((i) => `node-${i}`);
export const CHUNKS: readonly Chunk[] = buildChunks(NODES);

// Chunks down to one copy, from the trace's own protection figure.
export function singleCount(protectedPercent: number): number {
  return Math.round((CHUNK_COUNT * (100 - protectedPercent)) / 100);
}

// The chunks a node holds, in shelf order.
export function chunksOn(node: string, chunks: readonly Chunk[] = CHUNKS): Chunk[] {
  return chunks.filter((c) => c.nodes.includes(node));
}

// Survivor i sends its two chunks that were shared with the failed node to
// survivors i + 1 and i + 2 (mod the survivor count). On five survivors that
// is a regular tournament: each of the 10 pairs is used once, and every node
// sends two and receives two.
//
// The list is in finishing order: every sender's first move, then every
// sender's second.
export function rebuildMoves(
  survivors: readonly string[],
  failed: string,
  chunks: readonly Chunk[] = CHUNKS,
): Move[] {
  const sorted = [...survivors].sort();
  const n = sorted.length;
  const rounds: Move[][] = [];
  sorted.forEach((from, i) => {
    const orphans = chunks.filter((c) => c.nodes.includes(from) && c.nodes.includes(failed));
    orphans.forEach((c, k) => {
      (rounds[k] ??= []).push({ chunk: c.id, from, to: sorted[(i + k + 1) % n] });
    });
  });
  return rounds.flat();
}

const BEFORE_POOL = new Set(["off", "cluster"]);
const AFTER_LOSS = new Set(["failure", "rebuild", "rebalanced", "steady"]);

function clamp(n: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, n));
}

// Every node's shelf at one step of the default trace, or null before the pool
// exists.
export function shelfFor(
  step: ShelfStep,
  nodes: readonly string[] = NODES,
  chunks: readonly Chunk[] = CHUNKS,
): Shelves | null {
  if (BEFORE_POOL.has(step.phase)) return null;
  const slots: Record<string, SlotState[]> = {};
  const blank = (): SlotState[] => Array.from({ length: SHELF_SLOTS }, () => "empty");
  const base: Shelves = { slots, failed: null, single: 0, moves: [], finished: 0, rebuilding: false };

  // The pool is formed but no volume has been carved: room, and nothing in it.
  if (step.phase === "pool") {
    nodes.forEach((n) => (slots[n] = blank()));
    return base;
  }

  const lit = new Set(step.activeRegions);
  const dead = AFTER_LOSS.has(step.phase) ? nodes.filter((n) => !lit.has(n)) : [];
  // The layout draws one failure. Anything else falls back to full shelves.
  const failed = dead.length === 1 ? dead[0] : null;

  nodes.forEach((n) => {
    const shelf = blank();
    chunksOn(n, chunks).forEach((_, i) => (shelf[i] = "copy"));
    slots[n] = shelf;
  });
  if (!failed) return base;

  const survivors = nodes.filter((n) => n !== failed);
  const moves = rebuildMoves(survivors, failed, chunks);
  const single = clamp(singleCount(step.protectedPercent), 0, moves.length);
  const finished = moves.length - single;
  const rebuilding = step.phase === "rebuild";
  const healed = single === 0;

  // The dead node: its copies are gone. Once the pool has healed without it,
  // the shelf is simply not part of the pool.
  slots[failed] = slots[failed].map((s) => (s === "copy" && !healed ? "lost" : "empty"));

  const landed: Record<string, number> = {};
  moves.forEach((m, i) => {
    const done = i < finished;
    const src = chunksOn(m.from, chunks).findIndex((c) => c.id === m.chunk);
    if (!done) slots[m.from][src] = "only";
    const base10 = chunksOn(m.to, chunks).length;
    const slot = base10 + (landed[m.to] ?? 0);
    landed[m.to] = (landed[m.to] ?? 0) + 1;
    // A slot whose copy has not landed is "incoming" only while the rebuild
    // runs; at the moment of failure nothing is in flight yet.
    if (done) slots[m.to][slot] = "rebuilt";
    else if (rebuilding) slots[m.to][slot] = "incoming";
  });

  return { slots, failed, single, moves, finished, rebuilding };
}

export function count(shelf: readonly SlotState[], state: SlotState): number {
  return shelf.filter((s) => s === state).length;
}

// Copies a node holds right now: everything but empty, lost and in-flight slots.
export function copiesHeld(shelf: readonly SlotState[]): number {
  return count(shelf, "copy") + count(shelf, "only") + count(shelf, "rebuilt");
}

// "holds 10 copies, 2 of them the only copy": appended to the node's name for
// a screen reader.
export function shelfWords(shelf: readonly SlotState[]): string {
  const lost = count(shelf, "lost");
  if (lost > 0) return `offline, its ${lost} copies lost`;
  const held = copiesHeld(shelf);
  const only = count(shelf, "only");
  const incoming = count(shelf, "incoming");
  let words = `holds ${held} ${held === 1 ? "copy" : "copies"} in ${SHELF_SLOTS} slots`;
  if (only > 0) words += `, ${only} of them the only copy`;
  if (incoming > 0) words += `, ${incoming} more arriving`;
  return words;
}

// Whether a move is drawn solid (its copy has landed).
export function moveDone(shelves: Shelves, index: number): boolean {
  return index < shelves.finished;
}

// The free share each node needed before the failure, as the bar's caption.
export function spareWords(nodes: number = NODES.length): string {
  const used = (CHUNK_COUNT * 2) / nodes;
  const free = SHELF_SLOTS - used;
  return (
    `Free before the failure: ${free} of ${SHELF_SLOTS} slots on every node (1/${SHELF_SLOTS / free}). ` +
    `One node's ${used} copies spread over the other ${nodes - 1} take ${used / (nodes - 1)} slots each, ` +
    `so a pool more than ${((100 * used) / SHELF_SLOTS).toFixed(1)}% full could not have healed.`
  );
}
