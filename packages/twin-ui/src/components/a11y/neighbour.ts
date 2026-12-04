// Spatial arrow-key navigation over a map's regions. Pure: no React, no DOM.

export interface MapRegion {
  id: string;
  label?: string;
  kind?: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export type Direction = "up" | "down" | "left" | "right";

/** How much a step sideways costs against a step in the arrow's direction. */
export const ORTHOGONAL_WEIGHT = 2;

const EPSILON = 1e-6;

/**
 * The nearest-neighbour rule, the same for every twin's map:
 *
 * 1. Every region is reduced to its centre point.
 * 2. A region is a candidate only if its centre lies strictly further along
 *    the arrow's direction than the current region's centre. A region that
 *    shares the centre (a container around the current one) is never a
 *    candidate, so an arrow key always moves across the picture.
 * 3. Each candidate costs (distance along the arrow) + ORTHOGONAL_WEIGHT x
 *    (distance across it). Weighting the sideways distance keeps Right moving
 *    along a row before it jumps to another row.
 * 4. The cheapest candidate wins; a tie goes to the region drawn first.
 * 5. With no candidate the focus stays where it is (null is returned). There
 *    is no wrap-around: the edge of the map is an edge.
 */
export function nearestNeighbour(
  regions: readonly MapRegion[],
  fromId: string,
  direction: Direction,
): string | null {
  const from = regions.find((r) => r.id === fromId);
  if (!from) return null;
  const fx = from.x + from.w / 2;
  const fy = from.y + from.h / 2;
  let best: string | null = null;
  let bestCost = Infinity;
  for (const r of regions) {
    if (r.id === fromId) continue;
    const dx = r.x + r.w / 2 - fx;
    const dy = r.y + r.h / 2 - fy;
    let along: number;
    let across: number;
    if (direction === "right") [along, across] = [dx, Math.abs(dy)];
    else if (direction === "left") [along, across] = [-dx, Math.abs(dy)];
    else if (direction === "down") [along, across] = [dy, Math.abs(dx)];
    else [along, across] = [-dy, Math.abs(dx)];
    if (along <= EPSILON) continue;
    const cost = along + ORTHOGONAL_WEIGHT * across;
    if (cost < bestCost - EPSILON) {
      best = r.id;
      bestCost = cost;
    }
  }
  return best;
}

const ARROWS: Record<string, Direction> = {
  ArrowUp: "up",
  ArrowDown: "down",
  ArrowLeft: "left",
  ArrowRight: "right",
};

export function arrowDirection(key: string): Direction | null {
  return ARROWS[key] ?? null;
}
