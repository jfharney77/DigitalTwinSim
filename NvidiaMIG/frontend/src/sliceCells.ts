// DCI-131: the arithmetic behind GpuView's slice cells, idle hatching, queue
// bar and time-slicing outline. Pure: numbers in, geometry out, in the
// anatomy's own map units. No React and no imports, so `node --test` runs it
// as it stands (frontend/test/sliceCells.test.ts).
//
// One scale throughout: an SM slice is UNITS_PER_SLICE units of work (the
// engine's constant of the same name, backend/app/engine.py) and is drawn as
// wide as one slice of the instance's SM block (anatomy.py's SM_UNIT).

/** Units of work one SM slice delivers per unit time (engine.py). */
export const UNITS_PER_SLICE = 100;

/** Instance phases in which an instance delivers nothing (engine.py DOWN). */
const DOWN: readonly string[] = ["none", "faulted", "reset"];

/** The part of a region the helpers read: an instance's SM block. */
export interface SmBlock {
  x: number;
  w: number;
  smSlices: number;
}

export interface Cell {
  x: number;
  w: number;
  /** How much of the cell is delivering, 0..1, measured from its left edge. */
  fill: number;
}

/** An instance's size in units of work, from its SM block. */
export function sizeOf(region: SmBlock): number {
  return region.smSlices * UNITS_PER_SLICE;
}

/** Map units per unit of work in this block. */
export function unitWidth(region: SmBlock): number {
  return region.smSlices > 0 ? region.w / (region.smSlices * UNITS_PER_SLICE) : 0;
}

/**
 * One cell per SM slice. Work fills the cells left to right, so the filled
 * width over the block's width is `delivered / size`.
 */
export function cellsFor(region: SmBlock, delivered: number, size: number): Cell[] {
  const n = region.smSlices;
  if (n <= 0 || size <= 0) return [];
  const w = region.w / n;
  const per = size / n;
  const got = Math.max(0, Math.min(delivered, size));
  const cells: Cell[] = [];
  for (let k = 0; k < n; k++) {
    const fill = Math.max(0, Math.min(1, (got - k * per) / per));
    cells.push({ x: region.x + k * w, w, fill });
  }
  return cells;
}

/** The delivering part of each cell that has one. */
export function filledRects(cells: Cell[]): { x: number; w: number }[] {
  return cells.filter((c) => c.fill > 0).map((c) => ({ x: c.x, w: c.w * c.fill }));
}

/** The part of each cell that is not delivering. */
export function unfilledRects(cells: Cell[]): { x: number; w: number }[] {
  return cells
    .filter((c) => c.fill < 1)
    .map((c) => ({ x: c.x + c.w * c.fill, w: c.w * (1 - c.fill) }));
}

/**
 * The share of each cell that the power cap took: from what the instance
 * delivers up to what it would have delivered at full clock.
 */
export function lostRects(
  region: SmBlock,
  delivered: number,
  lost: number,
  size: number,
): { x: number; w: number }[] {
  if (lost <= 0) return [];
  const full = cellsFor(region, delivered + lost, size);
  const got = cellsFor(region, delivered, size);
  return full
    .map((c, k) => ({ x: c.x + c.w * got[k].fill, w: c.w * (c.fill - got[k].fill) }))
    .filter((r) => r.w > 1e-9);
}

export interface LaneWork {
  /** Instance phases, instance 1 first. */
  phases: readonly string[];
  demand: readonly number[];
  delivered: readonly number[];
  sizes: readonly number[];
}

/**
 * Idle units per lane that somebody else is waiting for: an instance that is
 * up has `size - delivered` idle, counted only while some other instance
 * that exists asks for more than it gets. With nobody waiting the idle
 * capacity is just idle, and this returns zeros.
 */
export function idleUnits({ phases, demand, delivered, sizes }: LaneWork): number[] {
  const waiting = phases.map(
    (p, i) => p !== "none" && (demand[i] ?? 0) > (delivered[i] ?? 0),
  );
  return phases.map((p, i) => {
    if (DOWN.includes(p)) return 0;
    if (!waiting.some((w, j) => w && j !== i)) return 0;
    return Math.max(0, (sizes[i] ?? 0) - (delivered[i] ?? 0));
  });
}

export interface QueueBar {
  x: number;
  /** Drawn width: the demand on the cells' scale, cut off at `laneRight`. */
  w: number;
  /** Where the bar stops when it was cut off; null when the demand fits. */
  wallX: number | null;
  /** Units asked for and not delivered: demand beyond the instance's size. */
  overflow: number;
}

/**
 * The demand bar under an instance's cells, on the cells' own scale. It
 * starts at the block's left edge and never passes `laneRight`.
 */
export function queueBar(
  region: SmBlock,
  demand: number,
  size: number,
  laneRight: number,
): QueueBar {
  const full = Math.max(0, demand) * unitWidth(region);
  const room = Math.max(0, laneRight - region.x);
  const clipped = full > room;
  return {
    x: region.x,
    w: clipped ? room : full,
    wallX: clipped ? laneRight : null,
    overflow: Math.max(0, demand - size),
  };
}

/**
 * What time-slicing would have delivered, on the same scale: an outline
 * from the block's left edge, kept inside `bandRight` (the lane's own band).
 */
export function ghostBar(
  region: SmBlock,
  cfDelivered: number,
  bandRight: number,
): { x: number; w: number } {
  const w = Math.max(0, cfDelivered) * unitWidth(region);
  return { x: region.x, w: Math.min(w, Math.max(0, bandRight - region.x)) };
}

/** One lane's clause for the map's aria-label. */
export function laneClause(
  idx: number,
  phase: string,
  demand: number,
  delivered: number,
  cfDelivered: number,
  idleElsewhere: number,
  ownIdle: number,
  lost = 0,
): string {
  const who = `instance ${idx}`;
  if (phase === "none") return `${who} not created`;
  if (phase === "faulted") return `${who} faulted and delivers nothing`;
  if (phase === "reset") return `${who} stopped by the GPU reset, 0 of ${demand} asked`;
  if (phase === "created") {
    // Created and running nothing: idle, or asked for work it cannot start
    // (in a lab, a tenant whose memory need does not fit its instance).
    let c = demand > 0 ? `${who} is asked for ${demand} and runs none of it` : `${who} created, idle`;
    if (ownIdle > 0) c += `; ${ownIdle} idle units it cannot lend`;
    return c;
  }
  let s = `${who} delivers ${delivered} of ${demand} asked`;
  if (lost > 0) s += `; ${lost} lost to the GPU's power cap`;
  const queued = demand - delivered - lost;
  if (queued > 0) {
    s += `; ${queued} queued`;
    if (idleElsewhere > 0) s += `; ${idleElsewhere} idle units elsewhere it cannot use`;
  }
  if (ownIdle > 0) s += `; ${ownIdle} idle units it cannot lend`;
  if (cfDelivered !== delivered) s += `; ${cfDelivered} under time-slicing`;
  return s;
}

// --- the layout GpuView draws ----------------------------------------------

/** An instance's SM block with its vertical extent: the lane's band. */
export interface SmLane extends SmBlock {
  y: number;
  h: number;
}

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface LaneMarks {
  /** Instance number, 1-based. */
  idx: number;
  phase: string;
  size: number;
  demand: number;
  delivered: number;
  cfDelivered: number;
  /** One frame per SM slice. */
  cells: Rect[];
  /** The delivering part of the cells. */
  filled: Rect[];
  /** The idle part of the cells, drawn only while somebody else is waiting. */
  hatched: Rect[];
  /** Idle units the hatching shows; 0 when nothing is hatched. */
  idle: number;
  /** Units the power cap took, and the cell parts that show them. */
  lost: number;
  lostCells: Rect[];
  /** A faulted or reset instance: its cells are empty and crossed. */
  crossed: boolean;
  /** The demand bar, drawn only while work is queued. */
  queue: (Rect & { wall: Rect; overflow: number; label: string }) | null;
  /** The time-slicing outline; `w` is 0 when time-slicing delivers nothing. */
  ghost: Rect | null;
}

// Rows inside the 9-unit lane, from its top edge: the block's own label sits
// above 3.2, the instance tag is in the memory block, not here.
const CELL_Y = 3.4;
const CELL_H = 2.2;
const GHOST_PAD = 0.2;
const QUEUE_Y = 6.7;
const QUEUE_H = 1.1;
const WALL_W = 0.5;

/**
 * Every mark of the wall, per lane, in map units. `sm` holds the SM blocks
 * instance 1 first (null where the map has none); `bandRight` is the right
 * edge of each lane's band. Nothing returned for a lane leaves that lane's
 * band: test/sliceCells.test.ts checks it on every step of both traces.
 */
export function wallMarks(
  sm: readonly (SmLane | null)[],
  bandRight: readonly number[],
  work: Omit<LaneWork, "sizes"> & {
    cfDelivered: readonly number[];
    /** The clock the GPU runs at, 0..1, and what that cost each lane. */
    clockFactor?: number;
    lost?: readonly number[];
  },
): LaneMarks[] {
  const sizes = sm.map((r) => (r ? sizeOf(r) : 0));
  // Capacity the lower clock took is not idle: nobody could be lent it.
  const clock = work.clockFactor ?? 1;
  const idle = idleUnits({ ...work, sizes: sizes.map((s) => s * clock) });
  const out: LaneMarks[] = [];
  sm.forEach((r, i) => {
    const phase = work.phases[i];
    if (!r || phase === undefined || phase === "none") return;
    const size = sizes[i];
    const demand = work.demand[i] ?? 0;
    const delivered = work.delivered[i] ?? 0;
    const cf = work.cfDelivered[i] ?? 0;
    const row = (p: { x: number; w: number }): Rect => ({
      x: p.x,
      w: p.w,
      y: r.y + CELL_Y,
      h: CELL_H,
    });
    const cells = cellsFor(r, delivered, size);
    const crossed = phase === "faulted" || phase === "reset";
    const working = phase === "running" || phase === "saturated" || crossed;
    // The bar stops where the instance's own slices stop.
    const q = queueBar(r, demand, size, r.x + r.w);
    const g = ghostBar(r, cf, bandRight[i] ?? r.x + r.w);
    out.push({
      idx: i + 1,
      phase,
      size,
      demand,
      delivered,
      cfDelivered: cf,
      cells: cells.map(row),
      filled: crossed ? [] : filledRects(cells).map(row),
      hatched: idle[i] > 0 ? unfilledRects(cells).map(row) : [],
      idle: idle[i],
      lost: work.lost?.[i] ?? 0,
      lostCells: lostRects(r, delivered, work.lost?.[i] ?? 0, size).map(row),
      crossed,
      queue:
        // Only work that is running can queue behind the instance's edge.
        (phase === "running" || phase === "saturated") && q.overflow > 0 && q.wallX !== null
          ? {
              x: q.x,
              w: q.w,
              y: r.y + QUEUE_Y,
              h: QUEUE_H,
              wall: {
                x: q.wallX - WALL_W / 2,
                w: WALL_W,
                y: r.y + CELL_Y - GHOST_PAD,
                h: QUEUE_Y + QUEUE_H + GHOST_PAD - (CELL_Y - GHOST_PAD),
              },
              overflow: q.overflow,
              label: `+${q.overflow} queued`,
            }
          : null,
      ghost: working || cf > 0
        ? { x: g.x, w: g.w, y: r.y + CELL_Y - GHOST_PAD, h: CELL_H + 2 * GHOST_PAD }
        : null,
    });
  });
  return out;
}

/** The aria-label's sentence for a step: one clause per lane. */
export function wallSentence(marks: readonly LaneMarks[]): string {
  const idleAll = marks.reduce((n, m) => n + m.idle, 0);
  return marks
    .map((m) =>
      laneClause(m.idx, m.phase, m.demand, m.delivered, m.cfDelivered, idleAll - m.idle, m.idle, m.lost),
    )
    .join(". ");
}
