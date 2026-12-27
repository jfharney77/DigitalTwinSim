// DCI-231. Pure geometry for the rings around the parts with no spare and
// for the downtime band. Coordinates are the anatomy's own units.

export interface Box {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Ring {
  id: string;
  cx: number;
  cy: number;
  halfW: number;
  halfH: number;
  // The part fails on this step.
  failed: boolean;
}

export const RING_PAD = 0.8;

// One ring per id. An id with no region is an error, not a missing ring.
export function rings(regions: readonly Box[], ids: readonly string[], failed: readonly string[] = []): Ring[] {
  return ids.map((id) => {
    const r = regions.find((b) => b.id === id);
    if (!r) throw new Error(`no region ${id} to ring`);
    return {
      id,
      cx: r.x + r.w / 2,
      cy: r.y + r.h / 2,
      halfW: r.w / 2 + RING_PAD,
      halfH: r.h / 2 + RING_PAD,
      failed: failed.includes(id),
    };
  });
}

// The count sits just outside the chassis' top right corner.
export function badgeAt(chassis: { x1: number; y0: number }, pad: number): { x: number; y: number } {
  return { x: chassis.x1 + pad + 2.4, y: chassis.y0 - pad + 1.2 };
}

export type CellKind = "planned" | "unplanned" | "ahead";

export interface Cell {
  x: number;
  w: number;
  hours: number;
  kind: CellKind;
}

export const hoursPerCell = (total: number): number => (total <= 60 ? 1 : 2);

// Planned hours first, then unplanned, then what the year has still to
// come. The last cell of each kind is narrower when its hours are not whole.
export function downtimeCells(planned: number, unplanned: number, total: number, width: number): Cell[] {
  if (total <= 0) return [];
  const size = hoursPerCell(total);
  const scale = width / total;
  const gap = Math.min(0.2, size * scale * 0.15);
  const cells: Cell[] = [];
  let at = 0;
  const fill = (kind: CellKind, hours: number) => {
    for (let left = hours; left > 1e-9; left -= size) {
      const h = Math.min(size, left);
      cells.push({ x: at * scale, w: Math.max(h * scale - gap, 0.05), hours: h, kind });
      at += h;
    }
  };
  fill("planned", planned);
  fill("unplanned", unplanned);
  fill("ahead", total - planned - unplanned);
  return cells;
}
