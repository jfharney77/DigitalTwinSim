// The arithmetic behind the heat overlay on RackView (DCI-221): branch tint by
// coolant rise, branch width by the board's watts, a ring round each drawn
// board's four GPUs once fused, ticks once the fabric is up, and the air share.
// Pure. It reads coolantRiseC, itWatts, airWatts, domainsFused and fabricUp
// from the trace, and the map's regions; nothing else.

import type { PowerOnState, RackRegion } from "./types";

type Box = Pick<RackRegion, "id" | "kind" | "x" | "y" | "w" | "h">;

const COOL = [0x3f, 0x8f, 0xd8];
const WARM = [0xe8, 0x6a, 0x33];

/** The end of the colour ramp: the trace's own largest rise. */
export function maxRise(trace: PowerOnState[]): number {
  return Math.max(0, ...trace.map((s) => s.coolantRiseC));
}

/** Cool at no rise, warm at the trace's largest, clamped outside that. */
export function riseTint(riseC: number, maxC: number): string {
  const t = maxC > 0 ? Math.min(1, Math.max(0, riseC / maxC)) : 0;
  const mix = COOL.map((c, i) => Math.round(c + (WARM[i] - c) * t));
  return `#${mix.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
}

/** Boards in the rack, drawn or not: the number of domains the trace fuses. */
export function boardsPerRack(trace: PowerOnState[]): number {
  return Math.max(0, ...trace.map((s) => s.domainsFused));
}

/** Drawn boards that are powered off: their GPUs are marked failed. */
export function downBoards(state: PowerOnState): string[] {
  const out = (state.failedRegions ?? []).filter((id) => id.startsWith("gpu"));
  return [...new Set(out.map((id) => id.slice(id.lastIndexOf("-") + 1)))];
}

/** One powered board's share of the rack's IT load. */
export function boardWatts(state: PowerOnState, boards: number): number {
  const powered = boards - downBoards(state).length;
  return powered > 0 ? state.itWatts / powered : 0;
}

/** Width in the map's units, on a square-root scale so 80 W stays visible. */
export function branchStroke(watts: number, maxW: number): number {
  return watts > 0 && maxW > 0 ? 0.4 + 2.2 * Math.sqrt(watts / maxW) : 0;
}

export function branches<T extends Box>(regions: T[]): { board: string; region: T }[] {
  return regions
    .filter((r) => r.kind === "coldplate" && r.id.startsWith("branch-"))
    .map((region) => ({ board: region.id.slice("branch-".length), region }));
}

export interface Ring {
  board: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

const PAD = 0.7;

/** One ring per drawn board round its own GPUs; none before the fuse. */
export function islandRings(regions: Box[], fused: number): Ring[] {
  if (!fused) return [];
  return branches(regions).map(({ board }) => {
    const gpus = regions.filter((r) => r.kind === "gpu" && r.id.endsWith(`-${board}`));
    const x = Math.min(...gpus.map((r) => r.x)) - PAD;
    const y = Math.min(...gpus.map((r) => r.y)) - PAD;
    const x1 = Math.max(...gpus.map((r) => r.x + r.w)) + PAD;
    const y1 = Math.max(...gpus.map((r) => r.y + r.h)) + PAD;
    return { board, x, y, w: x1 - x, h: y1 - y };
  });
}

/** "× 9": how many boards each drawn one stands for. */
export function standsFor(regions: Box[], boards: number): string | null {
  const drawn = branches(regions).length;
  return drawn && boards ? `× ${boards / drawn}` : null;
}

/** A short line out of each drawn board's SuperNICs once the fabric is up. */
export function fabricTicks(regions: Box[], fabricUp: boolean): { x1: number; x2: number; y: number }[] {
  if (!fabricUp) return [];
  return regions
    .filter((r) => r.id.startsWith("nic-"))
    .map((r) => ({ x1: r.x + r.w, x2: r.x + r.w + 1.8, y: r.y + r.h / 2 }));
}

/** The share of the load leaving in air. Zero on every step of this twin. */
export function airChute(airWatts: number, itWatts: number): number {
  return itWatts > 0 ? airWatts / itWatts : 0;
}
