import type { ObjectRegion, ObjectState } from "./types";

// Where one chunk is drawn on the node columns (DCI-121), kept free of React
// and the DOM so it can be tested with `node --test` (frontend/test/).
//
// Nothing here decides where a piece lives: the engine's `sampleChunk` says
// which nodes hold the three copies, which node holds each of the sixteen
// fragments and which fragments left which node on the rebalance step. This
// file only turns those node numbers into rectangles inside the columns the
// anatomy already draws. Coordinates are the anatomy's own (no margin).

// --- geometry, in anatomy units ----------------------------------------------

export const PIP_W = 3.2;
export const PIP_H = 1.1;
export const PIP_GAP = 0.3;
// Clear space between the column's bottom edge and its first pip.
export const PIP_FLOOR = 0.6;
export const COPY_H = 1.6;
// The copy bar sits under the column's "n3" label, which ends about here.
export const COPY_TOP = 3.7;
export const RING_PAD = 0.3;
export const BADGE_SIZE = 1.5;
export const CAPTION_SIZE = 1.4;
// Baselines of the two caption rows under the node row, below its bottom edge.
export const CAPTION_DROP = [2.2, 4.2];

// Paint that is not a region kind's colour. The captions use the map's own
// caption grey on its panel colour; a moving piece takes the diagram's accent
// (twin-ui tokens.css --accent), which the reader already knows as "doing
// work on this step".
export const CAPTION_COLOR = "#8494aa";
export const PANEL_COLOR = "#0d1420";
export const MOVE_COLOR = "#ffd23f";

export type PipKind = "data" | "coding";

export interface Pip {
  /** Fragment number, 1 to 16; data fragments come first. */
  fragment: number;
  kind: PipKind;
  node: number;
  x: number;
  y: number;
  w: number;
  h: number;
  /** True on the step this fragment arrived from another node. */
  moved: boolean;
}

export interface CopyBar {
  node: number;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Ring {
  node: number;
  count: number;
  x: number;
  y: number;
  w: number;
  h: number;
  /** Centre and baseline of the "×2" badge above the ring. */
  badgeX: number;
  badgeY: number;
}

export interface Arc {
  fragment: number;
  from: number;
  to: number;
  /** The slot the fragment left, drawn as an empty outline. */
  left: { x: number; y: number; w: number; h: number };
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  /** Control point of the quadratic curve between the two. */
  cx: number;
  cy: number;
}

export interface NodeLayout {
  node: number;
  regionId: string;
  joined: boolean;
  pips: Pip[];
  copy: CopyBar | null;
}

export interface PipLayout {
  nodes: NodeLayout[];
  pips: Pip[];
  copies: CopyBar[];
  /** Nodes holding more than one fragment of the chunk. */
  doubled: Set<number>;
  rings: Ring[];
  arcs: Arc[];
  /** Region ids of the columns that have not joined the cluster yet. */
  hollow: string[];
  joined: (node: number) => boolean;
}

const nodeId = (node: number) => `dn-${node}`;

/** The node columns, by node number, read from the anatomy's regions. */
export function nodeColumns(regions: readonly ObjectRegion[]): Map<number, ObjectRegion> {
  const out = new Map<number, ObjectRegion>();
  for (const r of regions) {
    const m = /^dn-(\d+)$/.exec(r.id);
    if (m && r.kind === "datanode") out.set(Number(m[1]), r);
  }
  return out;
}

/** The rectangle of the pip in `slot` (0 is the bottom) of a column. */
export function slotRect(col: ObjectRegion, slot: number) {
  return {
    x: col.x + (col.w - PIP_W) / 2,
    y: col.y + col.h - PIP_FLOOR - PIP_H - slot * (PIP_H + PIP_GAP),
    w: PIP_W,
    h: PIP_H,
  };
}

export function fragmentKind(fragment: number, total: number, state: ObjectState): PipKind {
  // The engine deals data fragments first; the last `fragmentLossesTolerated`
  // of a sealed chunk are the coding ones (16 - 12 = 4 in the trace).
  const coding = Math.min(state.fragmentLossesTolerated, total);
  return fragment <= total - coding ? "data" : "coding";
}

export function pipLayout(state: ObjectState, regions: readonly ObjectRegion[]): PipLayout {
  const cols = nodeColumns(regions);
  const chunk = state.sampleChunk;
  const joined = (node: number) => node <= state.nodes;
  const total = chunk.fragmentNodes.length;
  const movedSet = new Set(chunk.movedFragments);

  const byNode = new Map<number, Pip[]>();
  const pips: Pip[] = [];
  chunk.fragmentNodes.forEach((node, i) => {
    const col = cols.get(node);
    if (!col) return;
    const list = byNode.get(node) ?? [];
    byNode.set(node, list);
    const fragment = i + 1;
    const pip: Pip = {
      fragment,
      kind: fragmentKind(fragment, total, state),
      node,
      ...slotRect(col, list.length),
      moved: movedSet.has(fragment),
    };
    list.push(pip);
    pips.push(pip);
  });

  const copies: CopyBar[] = [];
  for (const node of chunk.mirrorNodes) {
    const col = cols.get(node);
    if (!col) continue;
    copies.push({
      node,
      x: col.x + (col.w - PIP_W) / 2,
      y: col.y + COPY_TOP,
      w: PIP_W,
      h: COPY_H,
    });
  }

  const doubled = new Set<number>();
  const rings: Ring[] = [];
  for (const [node, list] of byNode) {
    if (list.length < 2) continue;
    doubled.add(node);
    const top = list[list.length - 1];
    const bottom = list[0];
    const y = top.y - RING_PAD;
    rings.push({
      node,
      count: list.length,
      x: top.x - RING_PAD,
      y,
      w: PIP_W + 2 * RING_PAD,
      h: bottom.y + bottom.h + RING_PAD - y,
      badgeX: top.x + PIP_W / 2,
      badgeY: y - 0.6,
    });
  }

  // A fragment that moved left the slot above the ones that stayed behind.
  const arcs: Arc[] = [];
  const leftBehind = new Map<number, number>();
  chunk.movedFragments.forEach((fragment, i) => {
    const from = chunk.movedFrom[i];
    const to = chunk.fragmentNodes[fragment - 1];
    const fromCol = cols.get(from);
    const pip = pips.find((p) => p.fragment === fragment);
    if (!fromCol || !pip) return;
    const gone = leftBehind.get(from) ?? 0;
    leftBehind.set(from, gone + 1);
    const left = slotRect(fromCol, (byNode.get(from)?.length ?? 0) + gone);
    const x1 = left.x + left.w / 2;
    const x2 = pip.x + pip.w / 2;
    arcs.push({
      fragment,
      from,
      to,
      left,
      x1,
      y1: left.y,
      x2,
      y2: pip.y,
      cx: (x1 + x2) / 2,
      // High enough to read as an arc, low enough to stay under the labels.
      cy: fromCol.y + COPY_TOP + 0.6,
    });
  });

  const nodes: NodeLayout[] = [...cols.keys()]
    .sort((a, b) => a - b)
    .map((node) => ({
      node,
      regionId: nodeId(node),
      joined: joined(node),
      pips: byNode.get(node) ?? [],
      copy: copies.find((c) => c.node === node) ?? null,
    }));

  return {
    nodes,
    pips,
    copies,
    doubled,
    rings,
    arcs,
    hollow: nodes.filter((n) => !n.joined).map((n) => n.regionId),
    joined,
  };
}

// --- words -------------------------------------------------------------------

const n = (x: number) => x.toLocaleString("en-US");

export interface ChunkCaptions {
  /** What is drawn: one chunk, standing for all of them. */
  chunk: string | null;
  /** "any 2 nodes may fail", from the trace's nodeLossesTolerated. */
  tolerance: string | null;
  /** Under the first column that has not joined. */
  joins: string | null;
  /** On the rebalance step: what moved and what did not. */
  move: string | null;
}

export function chunkCaptions(state: ObjectState, regions: readonly ObjectRegion[]): ChunkCaptions {
  const chunk = state.sampleChunk;
  const cols = nodeColumns(regions);
  const sealed = chunk.fragmentNodes.length > 0;
  const open = chunk.mirrorNodes.length > 0;
  const waiting = [...cols.keys()].filter((node) => node > state.nodes).sort((a, b) => a - b);
  const label = (node: number) => cols.get(node)?.label || `n${node}`;

  let what: string | null = null;
  if (open) what = `one open chunk, ${chunk.mirrorNodes.length} whole copies`;
  else if (sealed) {
    what =
      state.chunksSealed > 1
        ? `one chunk of ${n(state.chunksSealed)}, ${chunk.fragmentNodes.length} fragments`
        : `the first sealed chunk, ${chunk.fragmentNodes.length} fragments`;
  }

  let move: string | null = null;
  if (chunk.movedFrom.length > 0) {
    const share =
      chunk.movedFrom.length * 2 === chunk.fragmentNodes.length
        ? "half the fragments move"
        : `${chunk.movedFrom.length} of ${chunk.fragmentNodes.length} fragments move`;
    const keys = state.keysChanged === 0 ? "no key changes" : `${n(state.keysChanged)} keys change`;
    move = `${share}, ${keys}: ${n(state.fragmentsMoved)} moved, ${n(state.keysChanged)} keys changed`;
  }

  return {
    chunk: what,
    tolerance:
      (open || sealed) && state.nodeLossesTolerated > 0
        ? `any ${state.nodeLossesTolerated} nodes may fail`
        : null,
    joins:
      waiting.length === 0
        ? null
        : waiting.length === 1
          ? `${label(waiting[0])} joins at rebalance`
          : `${label(waiting[0])} to ${label(waiting[waiting.length - 1])} join at rebalance`,
    move,
  };
}

export interface CaptionLine {
  text: string;
  x: number;
  y: number;
  color: string;
  id: "chunk" | "joins" | "move";
}

/** Where the captions go: two rows under the node row. */
export function captionLines(state: ObjectState, regions: readonly ObjectRegion[]): CaptionLine[] {
  const cols = nodeColumns(regions);
  const first = cols.get(1);
  if (!first) return [];
  const c = chunkCaptions(state, regions);
  const bottom = first.y + first.h;
  const out: CaptionLine[] = [];
  const lead = [c.chunk, c.tolerance].filter(Boolean).join(" · ");
  if (lead) out.push({ id: "chunk", text: lead, x: first.x, y: bottom + CAPTION_DROP[0], color: CAPTION_COLOR });
  const hollow = cols.get(state.nodes + 1);
  if (c.joins && hollow) {
    // On the second row, under the hollow columns it names.
    out.push({ id: "joins", text: c.joins, x: hollow.x, y: bottom + CAPTION_DROP[1], color: CAPTION_COLOR });
  }
  // The move is told only once every node has joined, so the row is free.
  if (c.move && !c.joins) {
    out.push({ id: "move", text: c.move, x: first.x, y: bottom + CAPTION_DROP[1], color: CAPTION_COLOR });
  }
  return out;
}

/** Width of a caption in anatomy units: the map's labels are monospace,
 *  about 0.6 em a character. */
export function textWidth(text: string, fontSize = CAPTION_SIZE): number {
  return text.length * fontSize * 0.6;
}

const list = (items: string[]) =>
  items.length <= 1 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;

/** What each node column holds on this step, for the map's accessible names:
 *  "data fragments 3 and 11", "one whole copy of the open chunk". */
export function nodeNotes(state: ObjectState, regions: readonly ObjectRegion[]): Record<string, string> {
  const layout = pipLayout(state, regions);
  const out: Record<string, string> = {};
  for (const node of layout.nodes) {
    const parts: string[] = [];
    if (!node.joined) parts.push("not in the cluster yet");
    if (node.copy) parts.push("one whole copy of the open chunk");
    for (const kind of ["data", "coding"] as const) {
      const mine = node.pips.filter((p) => p.kind === kind).map((p) => String(p.fragment));
      if (mine.length) parts.push(`${kind} fragment${mine.length > 1 ? "s" : ""} ${list(mine)}`);
    }
    const arrived = node.pips.filter((p) => p.moved);
    if (arrived.length) {
      const arc = layout.arcs.find((a) => a.fragment === arrived[0].fragment);
      if (arc) parts.push(`moved here from node ${arc.from} on this step`);
    }
    if (parts.length) out[node.regionId] = list(parts);
  }
  return out;
}

// --- contrast (WCAG 2), for the test that checks the paint --------------------

function hexRgb(hex: string): [number, number, number] {
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as [number, number, number];
}

function luminance([r, g, b]: [number, number, number]): number {
  const lin = (v: number) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

export function contrast(aHex: string, bHex: string): number {
  const a = luminance(hexRgb(aHex));
  const b = luminance(hexRgb(bHex));
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}
