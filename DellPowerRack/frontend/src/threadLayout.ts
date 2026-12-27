// DCI-151: where RackView draws the connections made inside a rack, and the
// per-rack count of what was made where. Pure: no React, no DOM, nothing but
// the anatomy's regions and connections and the trace's `madeConnections`,
// so `npm test` (node --test) can run it against a trace saved from the
// engine (test/fixtures/delivery.json).
//
// All lengths are in the anatomy's own units (the map is 100 x 70). They are
// drawing choices, not measurements of a rack.
import type { Connection, RackId, RackRegion } from "./types";

type Medium = Connection["medium"];
// The fields of a region the layout reads; a test can pass just these.
export type LayoutRegion = Pick<RackRegion, "id" | "kind" | "x" | "y" | "w" | "h" | "rack">;
export type LayoutConnection = Pick<Connection, "id" | "source" | "target" | "medium" | "scope">;

export const RACKS: readonly RackId[] = ["compute", "network", "storage"];

// Horizontal offset per medium, so the four families do not overprint.
export const MEDIUM_OFFSET: Record<Medium, number> = {
  power: -0.6,
  data: -0.2,
  management: 0.2,
  coolant: 0.6,
};

// Where on a device's side each medium leaves it, as a fraction of its height.
const MEDIUM_FRACTION: Record<Medium, number> = {
  power: 0.2,
  data: 0.4,
  management: 0.6,
  coolant: 0.8,
};

// The trunk's centre, measured in from the cabling column's left edge, and
// the riser's, measured in from its right edge. The trunk carries a thread
// past the devices; the riser carries it through a shelf that lies between
// the column and the thread's other end, clear of the shelf's label.
const TRUNK_INSET = 0.75;
const RISER_INSET = 1.25;
// How far outside the column, or beyond a dock, a thread runs before it turns.
const CLEARANCE = 0.75;
const EPS = 1e-6;

export interface Point {
  x: number;
  y: number;
}

export interface ThreadPath {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  // The whole route from (x1, y1) to (x2, y2). A thread between two regions
  // that face each other is one segment; any other runs down the rack's
  // cabling column, so the route has corners.
  points: Point[];
}

const cx = (r: LayoutRegion) => r.x + r.w / 2;
const cy = (r: LayoutRegion) => r.y + r.h / 2;

function overlapX(a: LayoutRegion, b: LayoutRegion): [number, number] | null {
  const lo = Math.max(a.x, b.x);
  const hi = Math.min(a.x + a.w, b.x + b.w);
  return hi - lo > EPS ? [lo, hi] : null;
}

// True when a vertical line at x between the two regions crosses no other
// region, so the thread can be one straight segment.
function clearBetween(a: LayoutRegion, b: LayoutRegion, x: number, regions: LayoutRegion[]): boolean {
  const [upper, lower] = a.y <= b.y ? [a, b] : [b, a];
  const top = upper.y + upper.h;
  const bottom = lower.y;
  return !regions.some(
    (r) =>
      r.id !== a.id &&
      r.id !== b.id &&
      r.x < x - EPS &&
      r.x + r.w > x + EPS &&
      r.y < bottom - EPS &&
      r.y + r.h > top + EPS,
  );
}

// True when the vertical run at x from y0 to y1 crosses no region but `skip`.
function clearRun(x: number, y0: number, y1: number, skip: LayoutRegion[], regions: LayoutRegion[]): boolean {
  const top = Math.min(y0, y1);
  const bottom = Math.max(y0, y1);
  return !regions.some(
    (r) =>
      !skip.includes(r) &&
      r.x < x - EPS &&
      r.x + r.w > x + EPS &&
      r.y < bottom - EPS &&
      r.y + r.h > top + EPS,
  );
}

// The route from a region to the trunk at x = lane, ending on the trunk.
function toTrunk(
  r: LayoutRegion,
  cab: LayoutRegion,
  medium: Medium,
  regions: LayoutRegion[],
): Point[] {
  const off = MEDIUM_OFFSET[medium];
  const lane = cab.x + TRUNK_INSET + off;
  const beside = r.x + r.w <= cab.x + EPS && r.y >= cab.y - EPS && r.y + r.h <= cab.y + cab.h + EPS;
  if (beside) {
    // A device beside the column: straight out of its side.
    const y = r.y + r.h * MEDIUM_FRACTION[medium];
    return [{ x: r.x + r.w, y }, { x: lane, y }];
  }
  const above = cy(r) < cy(cab);
  const facing = above ? r.y + r.h : r.y;
  const columnEnd = above ? cab.y : cab.y + cab.h;
  const spans = (x: number) => r.x - EPS <= x && x <= r.x + r.w + EPS;
  if (spans(lane) && clearRun(lane, facing, columnEnd, [r, cab], regions)) {
    // The shelf next to the column: the trunk meets it.
    return [{ x: lane, y: facing }];
  }
  // Something lies between: leave the column, cross on the riser.
  const away = above ? -1 : 1;
  const riser = cab.x + cab.w - RISER_INSET + off;
  const yJog = columnEnd + away * (CLEARANCE - off * 0.6);
  const jog: Point[] = [{ x: riser, y: yJog }, { x: lane, y: yJog }];
  if (spans(riser)) return [{ x: riser, y: facing }, ...jog];
  // A dock to one side of the column: out of its edge, then across.
  const x = Math.min(r.x + r.w - 0.6, Math.max(r.x + 0.6, cx(r) + 3 + off));
  const yRun = facing - away * CLEARANCE;
  return [{ x, y: facing }, { x, y: yRun }, { x: riser, y: yRun }, ...jog];
}

/** Where one connection's thread is drawn, or null if an end is missing. */
export function threadPath(c: LayoutConnection, regions: LayoutRegion[]): ThreadPath | null {
  const s = regions.find((r) => r.id === c.source);
  const t = regions.find((r) => r.id === c.target);
  if (!s || !t) return null;
  const off = MEDIUM_OFFSET[c.medium];
  const cab = regions.find((r) => r.kind === "cabling" && r.rack !== null && r.rack === s.rack && r.rack === t.rack);
  const isDevice = (r: LayoutRegion) =>
    !!cab && r.x + r.w <= cab.x + EPS && r.y >= cab.y - EPS && r.y + r.h <= cab.y + cab.h + EPS;
  const ov = overlapX(s, t);
  const directX = ov ? (ov[0] + ov[1]) / 2 + off : null;

  let points: Point[];
  if (directX !== null && !isDevice(s) && !isDevice(t) && clearBetween(s, t, directX, regions)) {
    const [upper, lower] = s.y <= t.y ? [s, t] : [t, s];
    const a = { x: directX, y: upper.y + upper.h };
    const b = { x: directX, y: lower.y };
    points = upper === s ? [a, b] : [b, a];
  } else if (cab) {
    const out = toTrunk(s, cab, c.medium, regions);
    const back = toTrunk(t, cab, c.medium, regions).reverse();
    points = [...out, ...back];
  } else {
    // No cabling column to run in: centre to centre.
    points = [{ x: cx(s) + off, y: cy(s) }, { x: cx(t) + off, y: cy(t) }];
  }
  const first = points[0];
  const last = points[points.length - 1];
  return { x1: first.x, y1: first.y, x2: last.x, y2: last.y, points };
}

export interface RackLedger {
  rack: RackId;
  // Made so far: in-rack connections, and this rack's site landings.
  factory: number;
  siteMade: number;
  // Totals the anatomy lists for this rack, made or not.
  internal: number;
  site: number;
  // In-rack connections made while the racks were on site. The trace keeps
  // this at zero; it is counted, not written down.
  inRackOnSite: number;
  // Connections made a second time on site (the failure scenario only).
  remade?: number;
}

/**
 * Count the connections by rack. `made` is the trace's `madeConnections` so
 * far; `madeOnSite` is the ids that became made on a step located on site
 * (see `madeOnSiteIds`). The engine's rule, `connection_ledger`, is the same:
 * an internal connection made on site is in-rack work done on site.
 */
export function rackLedger(
  connections: LayoutConnection[],
  regions: LayoutRegion[],
  made: ReadonlySet<string>,
  madeOnSite: ReadonlySet<string> = new Set(),
  // Unmade and made again on site: a second piece of work, not a second
  // connection, so it moves nothing out of the factory count.
  remade: ReadonlySet<string> = new Set(),
): RackLedger[] {
  const rackOf = new Map(regions.map((r) => [r.id, r.rack]));
  return RACKS.map((rack) => {
    const row: RackLedger = { rack, factory: 0, siteMade: 0, internal: 0, site: 0, inRackOnSite: 0 };
    for (const c of connections) {
      // A site landing belongs to the rack whose dock it lands at.
      const owner = c.scope === "site" ? rackOf.get(c.target) : rackOf.get(c.source);
      if (owner !== rack) continue;
      if (remade.has(c.id)) {
        row.remade = (row.remade ?? 0) + 1;
        if (c.scope === "internal") row.inRackOnSite += 1;
      }
      const isMade = made.has(c.id);
      if (c.scope === "site") {
        row.site += 1;
        if (isMade) row.siteMade += 1;
      } else {
        row.internal += 1;
        if (isMade && madeOnSite.has(c.id)) row.inRackOnSite += 1;
        else if (isMade) row.factory += 1;
      }
    }
    return row;
  });
}

/** Ids that became made, up to and including `cursor`, on a step located on site. */
export function madeOnSiteIds(
  trace: { location: string; madeConnections: string[] }[],
  cursor: number,
): Set<string> {
  const out = new Set<string>();
  let before = new Set<string>();
  for (let i = 0; i <= cursor && i < trace.length; i++) {
    const step = trace[i];
    if (step.location === "site") {
      for (const id of step.madeConnections) if (!before.has(id)) out.add(id);
    }
    before = new Set(step.madeConnections);
  }
  return out;
}

/** The chip under a rack: "20 made at factory · 3 on site". */
export function ledgerText(row: RackLedger): string {
  const remade = row.remade ? ` · ${row.remade} remade` : "";
  return `${row.factory} made at factory · ${row.siteMade} on site${remade}`;
}

/** The fourth chip: the hero counter, drawn where the threads are. */
export function inRackOnSiteText(rows: RackLedger[]): string {
  return `in-rack work on site: ${rows.reduce((n, r) => n + r.inRackOnSite, 0)}`;
}
