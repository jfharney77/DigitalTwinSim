// Pure layout for what moves on the map (DCI-191): workload pips, the core
// grid on the two processors, the empty-but-powered old row, and the rack-unit
// ruler. Every count comes from the trace; only positions are worked out here.
// Coordinates are the anatomy's own (no drawing margin).

import type { ConsolidateState, FaultState, MapState, NodeRegion } from "./types";

export interface Glyph {
  x: number;
  y: number;
  size: number;
}

export interface CoreCell extends Glyph {
  committed: boolean;
}

export const GRID = 16; // 16 x 16 cells, one per core of one processor
export const PIP = 1.1;
const PIP_PITCH = 1.6;

/** Pips in one old server: a row under its label. */
export function pipCells(region: NodeRegion, n: number): Glyph[] {
  const x0 = region.x + (region.w - (8 * PIP_PITCH - (PIP_PITCH - PIP))) / 2;
  return Array.from({ length: n }, (_, i) => ({
    x: x0 + i * PIP_PITCH,
    y: region.y + region.h - PIP - 0.35,
    size: PIP,
  }));
}

/** A block of pips, filled row by row. */
export function blockCells(
  x: number,
  y: number,
  cols: number,
  n: number,
  pitch: number,
  size: number,
): Glyph[] {
  return Array.from({ length: n }, (_, i) => ({
    x: x + (i % cols) * pitch,
    y: y + Math.floor(i / cols) * pitch,
    size,
  }));
}

/** Where the pips that have landed on the R9825 sit: beside its footprint. */
export const TRAY = { x: 63, y: 50.6, cols: 26, pitch: 1.3 };

export function trayCells(n: number): Glyph[] {
  return blockCells(TRAY.x, TRAY.y, TRAY.cols, n, TRAY.pitch, 0.95);
}

/** One processor's share of a count split evenly over two (first gets the odd one). */
export function share(total: number, index: number, of = 2): number {
  return Math.floor(total / of) + (index < total % of ? 1 : 0);
}

/**
 * One processor's grid: `online` cells, the first `committed` of them filled
 * from the top-left. Empty before the processor is online.
 */
export function coreCells(region: NodeRegion, committed: number, online: number): CoreCell[] {
  const top = region.y + 3.6;
  const pitch = Math.min((region.w - 1.2) / GRID, (region.y + region.h - 0.6 - top) / GRID);
  const left = region.x + (region.w - pitch * GRID) / 2;
  return Array.from({ length: online }, (_, i) => ({
    x: left + (i % GRID) * pitch,
    y: top + Math.floor(i / GRID) * pitch,
    size: pitch * 0.8,
    committed: i < committed,
  }));
}

/**
 * The label for the empty, powered old row, or null when it is not the way
 * back: every old server still powered and none holding a workload.
 */
export function wayBackLabel(state: MapState): string | null {
  const n = state.oldPoweredPerServer.length;
  const all = n > 0 && state.oldPoweredPerServer.every(Boolean) && state.workloadsOnOld === 0;
  if (!all) return null;
  return `WAY BACK · ${n} × ${state.oldWatts / n} W = ${state.oldWatts.toLocaleString("en-US")} W`;
}

export type OldLook = "loaded" | "wayback" | "retired" | "pulled";

/** How old server `i` is drawn. */
export function oldLook(state: MapState, i: number): OldLook {
  if (isFault(state)) return "pulled";
  if (state.oldPoweredPerServer[i]) return state.oldPerServer[i] > 0 ? "loaded" : "wayback";
  return state.phase === "reclaim" || state.phase === "consolidated" ? "pulled" : "retired";
}

/** Workloads that left old servers between two states. */
export function departed(before: MapState, after: MapState): number {
  return after.oldPerServer.reduce((sum, n, i) => sum + Math.max(0, before.oldPerServer[i] - n), 0);
}

/** The ruler: bottom-aligned on the floor line, at two map units per rack unit. */
export const RULER = { x: 35.1, width: 0.9, floor: 57.6, unitsPerRu: 2 };

export function ruler(rackUnits: number): { y: number; height: number } {
  const height = rackUnits * RULER.unitsPerRu;
  return { y: RULER.floor - height, height };
}

export function isFault(state: MapState): state is FaultState {
  return "serverUp" in state;
}

/** Cores of the drawn (opened-up) R9825 only; a second one is a box of its own. */
export function drawnCores(state: ConsolidateState | FaultState): { online: number; committed: number } {
  if (!isFault(state)) return { online: state.coresOnlineNew, committed: state.coresCommittedNew };
  const servers = state.serverUp.filter(Boolean).length;
  if (!state.serverUp[0]) return { online: 0, committed: 0 };
  return {
    online: state.coresOnlineNew / servers,
    committed: state.coresCommittedNew * (state.serverWorkloads[0] / Math.max(1, state.workloadsOnNew)),
  };
}

/** Where the second R9825 is drawn: stacked on the to-scale footprint. */
export const SECOND = { x: 38, y: 45.5, w: 22, h: 5.7 };
