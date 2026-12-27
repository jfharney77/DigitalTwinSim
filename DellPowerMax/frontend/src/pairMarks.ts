// The pair, drawn (DCI-384). Pure geometry for four layers on the chassis
// map, every one derived from the anatomy and the trace the page already
// holds: the seam between Node A and Node B with a tick per lit part, the
// path from each cache to its own vault flash, the cache-mirroring link over
// the fabric, and the drives in the enclosure. Coordinates are in the
// anatomy's own units; nothing here knows a region id beyond its suffix, its
// kind and the two phase names the layers are tied to.

export interface Rect {
  id: string;
  kind: string;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Step {
  phase: string;
  activeRegions: string[];
}

export type Side = "a" | "b";
export type Point = [number, number];

const SUFFIX = /^(.*)-(a|b)(\d*)$/;

/** Which node a region belongs to, by its id's suffix; null for shared parts. */
export function sideOf(id: string): Side | null {
  const m = id.match(SUFFIX);
  return m ? (m[2] as Side) : null;
}

/** `cpu-a` <-> `cpu-b`, `iomod-a1` <-> `iomod-b1`; null for shared parts. */
export function partnerOf(id: string): string | null {
  const m = id.match(SUFFIX);
  return m ? `${m[1]}-${m[2] === "a" ? "b" : "a"}${m[3]}` : null;
}

const cx = (r: Rect) => r.x + r.w / 2;
const cy = (r: Rect) => r.y + r.h / 2;

// --- the seam ---------------------------------------------------------------

export interface Seam {
  y: number;
  // Stretches of the seam not covered by a part both nodes share.
  segments: [number, number][];
}

/** The line between the two nodes: halfway between the bottom of the upper
 *  node's parts and the top of the lower node's. */
export function seam(regions: readonly Rect[]): Seam | null {
  const a = regions.filter((r) => sideOf(r.id) === "a");
  const b = regions.filter((r) => sideOf(r.id) === "b");
  if (a.length === 0 || b.length === 0) return null;
  const [upper, lower] = Math.min(...a.map((r) => r.y)) <= Math.min(...b.map((r) => r.y)) ? [a, b] : [b, a];
  const y = (Math.max(...upper.map((r) => r.y + r.h)) + Math.min(...lower.map((r) => r.y))) / 2;
  const paired = [...a, ...b];
  let segments: [number, number][] = [
    [Math.min(...paired.map((r) => r.x)), Math.max(...paired.map((r) => r.x + r.w))],
  ];
  for (const r of regions) {
    if (sideOf(r.id) !== null || r.y > y || r.y + r.h < y) continue;
    segments = segments.flatMap(([from, to]): [number, number][] => {
      if (r.x >= to || r.x + r.w <= from) return [[from, to]];
      const out: [number, number][] = [];
      if (r.x > from) out.push([from, r.x]);
      if (r.x + r.w < to) out.push([r.x + r.w, to]);
      return out;
    });
  }
  return { y, segments };
}

export const TICK_W = 0.9;
export const TICK_H = 0.65;
const TICK_GAP = 0.2;
const TICK_PITCH = 1.5;

export interface Tick {
  id: string;
  side: Side;
  // Top-left corner; TICK_W wide and TICK_H tall.
  x: number;
  y: number;
  // False when the partner on the other node is not lit.
  matched: boolean;
}

/** One tick at the seam for every lit part that belongs to a node. Parts
 *  stacked in one column get places side by side, the same places whatever is
 *  lit, so a tick does not move between steps. */
export function pairTicks(
  active: Iterable<string>,
  regions: readonly Rect[],
): { ticks: Tick[]; unmatched: string[] } {
  const line = seam(regions);
  if (!line) return { ticks: [], unmatched: [] };
  const lit = new Set(active);
  const ticks: Tick[] = [];
  for (const r of regions) {
    const side = sideOf(r.id);
    if (!side || !lit.has(r.id)) continue;
    const column = regions
      .filter((o) => sideOf(o.id) === side && Math.abs(cx(o) - cx(r)) < TICK_PITCH)
      .sort((p, q) => p.y - q.y);
    const place = column.findIndex((o) => o.id === r.id);
    const above = cy(r) < line.y;
    ticks.push({
      id: r.id,
      side,
      x: cx(r) + (place - (column.length - 1) / 2) * TICK_PITCH - TICK_W / 2,
      y: above ? line.y - TICK_GAP - TICK_H : line.y + TICK_GAP,
      matched: lit.has(partnerOf(r.id) ?? ""),
    });
  }
  return { ticks, unmatched: ticks.filter((t) => !t.matched).map((t) => t.id) };
}

/** A step lights both nodes alike when every lit node part's partner is lit. */
export function isSymmetric(active: readonly string[]): boolean {
  const lit = new Set(active);
  return active.every((id) => {
    const partner = partnerOf(id);
    return partner === null || lit.has(partner);
  });
}

/** Counted from the trace: steps that light anything, and how many of those
 *  light both nodes alike. `broken` lists the steps that do not. */
export function symmetricSteps(trace: readonly Step[]): {
  powered: number;
  symmetric: number;
  broken: number[];
} {
  const powered = trace.map((s, i) => ({ s, i })).filter(({ s }) => s.activeRegions.length > 0);
  const broken = powered.filter(({ s }) => !isSymmetric(s.activeRegions)).map(({ i }) => i);
  return { powered: powered.length, symmetric: powered.length - broken.length, broken };
}

// --- the vault path -----------------------------------------------------------

export interface Arrow {
  side: Side;
  from: Point;
  to: Point;
  // Dashed on a clean return: the vault is checked and nothing is restored.
  dashed: boolean;
}

/** On a `vault` step, one arrow from each node's cache to its own vault
 *  flash. None on any other step. */
export function vaultArrows(state: Step | null, regions: readonly Rect[], dirty = false): Arrow[] {
  if (!state || state.phase !== "vault") return [];
  const out: Arrow[] = [];
  for (const vault of regions.filter((r) => r.kind === "vault")) {
    const side = sideOf(vault.id);
    const cache = regions.find((r) => r.kind === "cache" && sideOf(r.id) === side);
    if (!side || !cache) continue;
    // Short of the cache's upright label.
    const y = vault.y + vault.h * 0.64;
    const leftward = cx(vault) < cx(cache);
    out.push({
      side,
      from: [leftward ? cache.x + cache.w * 0.25 : cache.x + cache.w * 0.75, y],
      // The head stops at the vault's near edge, short of its upright label.
      to: [leftward ? vault.x + vault.w * 0.78 : vault.x + vault.w * 0.22, y],
      dashed: !dirty,
    });
  }
  return out;
}

// --- the mirror link ----------------------------------------------------------

export interface MirrorPath {
  points: Point[];
  // The fabric parts the path goes through, in order.
  via: string[];
}

/** Cache to cache by way of each node's fabric adapter and the shared bus. */
export function mirrorPath(regions: readonly Rect[]): MirrorPath | null {
  const line = seam(regions);
  const find = (kind: string, side: Side | null) =>
    regions.find((r) => r.kind === kind && sideOf(r.id) === side);
  const [cacheA, cacheB] = [find("cache", "a"), find("cache", "b")];
  const [fabricA, fabricB] = [find("fabric", "a"), find("fabric", "b")];
  const bus = find("fabric", null);
  if (!line || !cacheA || !cacheB || !fabricA || !fabricB || !bus) return null;
  // Close to the seam on each node. The lower node's parts carry their labels
  // along the top edge, so its run sits below them and above the cache's
  // upright label.
  const inset = (r: Rect) => (cy(r) < line.y ? r.y + r.h - 3 : r.y + 4);
  // Down one edge of the first adapter and up the far edge of the second, so
  // the run on the bus is as long as an adapter is wide and the riser passes
  // beside the lower adapter's label, not through it.
  const EDGE = 0.6;
  const downX = fabricA.x + EDGE;
  const upX = fabricB.x + fabricB.w - EDGE;
  return {
    points: [
      [cx(cacheA), inset(cacheA)],
      [downX, inset(cacheA)],
      [downX, cy(bus)],
      [upX, cy(bus)],
      [upX, inset(cacheB)],
      [cx(cacheB), inset(cacheB)],
    ],
    via: [fabricA.id, bus.id, fabricB.id],
  };
}

/** True from the first step of `phase` on. */
export function since(trace: readonly Step[], cursor: number, phase: string): boolean {
  const first = trace.findIndex((s) => s.phase === phase);
  return first >= 0 && cursor >= first;
}

// --- the drives ---------------------------------------------------------------

/** The drive count the enclosure's own label states ("48× NVMe DME"). */
export function pipCount(label: string): number {
  const m = label.match(/(\d+)\s*[×x]/);
  return m ? Number(m[1]) : 0;
}

export interface Pip {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** `count` pips in two columns down the enclosure's long edges, leaving the
 *  middle for its label. */
export function drivePips(region: Rect, count: number): Pip[] {
  if (count <= 0) return [];
  const columns = 2;
  const rows = Math.ceil(count / columns);
  const w = Math.min(1.4, region.w * 0.16);
  const edge = Math.min(0.9, region.w * 0.1);
  const pitch = (region.h - 2 * edge) / rows;
  const h = pitch * 0.65;
  const xs = [region.x + edge, region.x + region.w - edge - w];
  return Array.from({ length: count }, (_, i) => ({
    x: xs[i % columns],
    y: region.y + edge + Math.floor(i / columns) * pitch + (pitch - h) / 2,
    w,
    h,
  }));
}

/** From the enclosure to the shared fabric bus, along the seam: the drives
 *  sit on the fabric, not on either node's board. */
export function driveLink(regions: readonly Rect[]): { from: Point; to: Point } | null {
  const enclosure = regions.find((r) => r.kind === "storage");
  const bus = regions.find((r) => r.kind === "fabric" && sideOf(r.id) === null);
  if (!enclosure || !bus) return null;
  const y = cy(bus);
  return enclosure.x < bus.x
    ? { from: [enclosure.x + enclosure.w, y], to: [bus.x, y] }
    : { from: [enclosure.x, y], to: [bus.x + bus.w, y] };
}

// --- what a screen reader is told ---------------------------------------------

export function describePair(
  trace: readonly Step[],
  cursor: number,
  regions: readonly Rect[],
): string {
  const state = trace[cursor] ?? null;
  const count = symmetricSteps(trace);
  const { ticks, unmatched } = pairTicks(state?.activeRegions ?? [], regions);
  const name = (id: string) => regions.find((r) => r.id === id)?.label ?? id;
  const enclosure = regions.find((r) => r.kind === "storage");
  const drives = enclosure ? pipCount(enclosure.label) : 0;
  const parts = [
    `Both nodes are lit alike on ${count.symmetric} of ${count.powered} powered steps.`,
    ticks.length === 0
      ? "No node part is lit on this step."
      : unmatched.length === 0
        ? `On this step ${ticks.length / 2} parts are lit on each node.`
        : `On this step these parts are lit without their partner: ${unmatched.map(name).join(", ")}.`,
  ];
  if (vaultArrows(state, regions).length > 0) {
    parts.push("A dashed arrow runs from each node's cache to its own vault flash.");
  }
  if (since(trace, cursor, "services") && mirrorPath(regions)) {
    parts.push("A line joins the two caches through both fabric adapters and the fabric bus.");
  }
  if (drives > 0) {
    parts.push(
      `${drives} drives in the enclosure are ${since(trace, cursor, "drives") ? "lit" : "not yet discovered"}, joined to the fabric bus by one line.`,
    );
  }
  return parts.join(" ");
}
