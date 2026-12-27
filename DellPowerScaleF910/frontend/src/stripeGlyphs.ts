// Pure geometry and wording for the stripe cells under each node pool and the
// ghost node after the F910 pool. Every figure comes from the trace's pool
// state; nothing here works out a capacity.

import type { PoolState } from "./types";

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Cell extends Box {
  parity: boolean;
}

export const CELLS_PER_NODE = 2;
// Extra frame width, in map units, for the ghost node right of the map.
export const GHOST_ROOM = 5.5;
export const GHOST_PHASES: readonly string[] = ["pool", "tiered"];

const CELL_H = 1.3;
const CELL_GAP = 0.3;
const ROW_GAP = 0.4;
const GHOST_W = 6;
const GHOST_GAP = 3;

/** Two cells under each node, the stripe's parity cells last. Empty for a pool
 *  with no stripe, or whose nodes do not match the stripe's width. */
export function stripeCells(
  nodes: readonly Box[],
  pool: Pick<PoolState, "stripeDataUnits" | "stripeParityUnits">,
): Cell[] {
  const total = pool.stripeDataUnits + pool.stripeParityUnits;
  if (total === 0 || total !== nodes.length * CELLS_PER_NODE) return [];
  return nodes.flatMap((n, node) =>
    Array.from({ length: CELLS_PER_NODE }, (_, k) => {
      const w = (n.w - CELL_GAP * (CELLS_PER_NODE - 1)) / CELLS_PER_NODE;
      return {
        x: n.x + k * (w + CELL_GAP),
        y: n.y + n.h + ROW_GAP,
        w,
        h: CELL_H,
        parity: node * CELLS_PER_NODE + k >= pool.stripeDataUnits,
      };
    }),
  );
}

export function stripeShape(
  pool: Pick<PoolState, "stripeDataUnits" | "stripeParityUnits">,
): string {
  return `${pool.stripeDataUnits}+${pool.stripeParityUnits}`;
}

export function stripeName(
  pool: Pick<PoolState, "model" | "stripeDataUnits" | "stripeParityUnits">,
): string {
  return (
    `${pool.model} pool stripe: ${pool.stripeDataUnits} data units and ` +
    `${pool.stripeParityUnits} parity units, two per node`
  );
}

export interface Ghost extends Box {
  lines: [string, string];
  name: string;
}

/** The dashed "one more node" after the F910 pool, on the steps that show it. */
export function ghostFor(
  pools: readonly PoolState[],
  phase: string,
  regions: ReadonlyMap<string, Box>,
): Ghost | null {
  if (!GHOST_PHASES.includes(phase)) return null;
  const pool = pools.find((p) => p.model === "F910" && p.provisioned);
  if (!pool || pool.nextNodeUsableTb === null) return null;
  const bar = regions.get(pool.id);
  const first = regions.get(pool.nodeIds[0]);
  if (!bar || !first) return null;
  const tb = Math.round(pool.nextNodeUsableTb);
  return {
    x: bar.x + bar.w + GHOST_GAP,
    y: bar.y,
    w: GHOST_W,
    h: first.y + first.h + ROW_GAP + CELL_H - bar.y + 2,
    lines: ["+1 node:", `+${tb} TB usable`],
    name:
      `One more ${pool.model} node, not in the cluster: it would add ${tb} TB ` +
      "usable, an upper bound before metadata and reserve",
  };
}
