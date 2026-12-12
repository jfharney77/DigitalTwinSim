// DCI-156: the arithmetic behind three layers NodeView draws on the power-on
// map from fields the trace already carries: each GPU's lane out to its own
// port, air streaks from the GPU fans, and a bar for one bank of supplies.
// Pure: no React, no DOM, and nothing imported at run time, so `node --test`
// runs it as it is (frontend/test/nodeGlyphs.test.ts).

/** The part of a region these functions read. */
export interface GlyphRegion {
  id: string;
  kind: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface GlyphLink {
  kind: string;
  a: string;
  b: string;
}

export interface GlyphAnatomy {
  regions: GlyphRegion[];
  links: GlyphLink[];
}

/**
 * One bank of supplies, in watts: six of Dell's twelve 3,200 W supplies.
 * Mirrors the engine's PSU_WATTS x PSU_COUNT / 2 (backend/app/engine.py);
 * backend/tests/test_frontend_fixture.py writes the engine's value into the
 * test fixture and the node test compares this constant with it. The
 * six-and-six split is the twin's stated assumption, not a Dell figure.
 */
export const BANK_WATTS = 19_200;

/** Percent of fan speed that one streak stands for (a drawing choice). */
export const PERCENT_PER_STREAK = 15;

/** Length of one air streak, in map units (a drawing choice). */
export const STREAK_LENGTH = 5;

export interface Hop {
  from: string;
  to: string;
  /** Both ends of the hop are in the step's active regions. */
  lit: boolean;
}

export interface Lane {
  gpu: string;
  hops: Hop[];
  /** The last region on the lane: the port the GPU's traffic leaves from. */
  end: string;
  /** Regions of kind "slot" on the lane. The drawn anatomy has none. */
  slotsCrossed: number;
}

/**
 * Each GPU's road out, found by following the anatomy's "fabric" links from
 * the GPU until no link leads on. Ids are never assumed, so an anatomy with a
 * different port layout still yields its own lanes.
 */
export function lanes(anatomy: GlyphAnatomy, active: ReadonlySet<string>): Lane[] {
  const kindOf = new Map(anatomy.regions.map((r) => [r.id, r.kind]));
  const next = new Map<string, string>();
  for (const l of anatomy.links) {
    if (l.kind === "fabric" && !next.has(l.a)) next.set(l.a, l.b);
  }
  const out: Lane[] = [];
  for (const r of anatomy.regions) {
    if (r.kind !== "gpu" || !next.has(r.id)) continue;
    const hops: Hop[] = [];
    const seen = new Set<string>([r.id]);
    let at = r.id;
    let slotsCrossed = 0;
    for (;;) {
      const to = next.get(at);
      if (to === undefined || seen.has(to)) break;
      hops.push({ from: at, to, lit: active.has(at) && active.has(to) });
      if (kindOf.get(to) === "slot") slotsCrossed += 1;
      seen.add(to);
      at = to;
    }
    out.push({ gpu: r.id, hops, end: at, slotsCrossed });
  }
  return out;
}

/** Streaks drawn per running fan bank at a fan speed. */
export function streakCount(fanPercent: number): number {
  if (!(fanPercent > 0)) return 0;
  return Math.round(fanPercent / PERCENT_PER_STREAK);
}

/** Streak opacity: follows the fan speed, capped so labels stay readable. */
export function streakOpacity(fanPercent: number): number {
  const p = Math.max(0, Math.min(100, fanPercent));
  return Math.round((0.15 + 0.5 * (p / 100)) * 1000) / 1000;
}

export interface Streak {
  fan: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  opacity: number;
}

/** A horizontal band, in map units, that streaks keep out of (a label row). */
export interface Band {
  y0: number;
  y1: number;
}

/** The stretches of [y0, y1] left after the bands are cut out, slivers dropped. */
function clearStretches(y0: number, y1: number, avoid: readonly Band[]): Band[] {
  let open: Band[] = [{ y0, y1 }];
  for (const b of avoid) {
    open = open.flatMap((o) => {
      if (b.y1 <= o.y0 || b.y0 >= o.y1) return [o];
      const parts: Band[] = [];
      if (b.y0 > o.y0) parts.push({ y0: o.y0, y1: b.y0 });
      if (b.y1 < o.y1) parts.push({ y0: b.y1, y1: o.y1 });
      return parts;
    });
  }
  const wide = open.filter((o) => o.y1 - o.y0 >= 1);
  return wide.length > 0 ? wide : [{ y0, y1 }];
}

/**
 * Short arrows from each running fan bank toward `toX` (the SuperNIC column).
 * `fans` is the GPU fan banks that are running on this step: the trace's
 * fanPercent covers the CPU fans too (30% at POST), so the caller passes only
 * the GPU fan regions the step lists as active, and none before step 3.
 * Streaks are spread evenly down each fan's height, skipping the `avoid`
 * bands (the rows the GPU labels sit on). Placement is a fixed stagger, never
 * random, so a step always draws the same.
 */
export function streaks(
  fanPercent: number,
  fans: readonly GlyphRegion[],
  toX: number,
  avoid: readonly Band[] = [],
): Streak[] {
  const n = streakCount(fanPercent);
  const opacity = streakOpacity(fanPercent);
  const out: Streak[] = [];
  fans.forEach((fan, f) => {
    const x0 = fan.x + fan.w + 1.5;
    const span = Math.max(0, toX - 1.5 - STREAK_LENGTH - x0);
    const open = clearStretches(fan.y, fan.y + fan.h, avoid);
    const room = open.reduce((sum, o) => sum + (o.y1 - o.y0), 0);
    for (let i = 0; i < n; i++) {
      // Golden-ratio stagger: neighbours never line up into a column.
      const t = (i * 0.618 + f * 0.27 + 0.11) % 1;
      const x1 = Math.round((x0 + t * span) * 100) / 100;
      // Walk the clear stretches to the streak's share of the open height.
      let along = ((i + 0.5) * room) / n;
      let y = open[open.length - 1].y1;
      for (const o of open) {
        if (along <= o.y1 - o.y0) {
          y = o.y0 + along;
          break;
        }
        along -= o.y1 - o.y0;
      }
      y = Math.round(y * 100) / 100;
      out.push({ fan: fan.id, x1, y1: y, x2: x1 + STREAK_LENGTH, y2: y, opacity });
    }
  });
  return out;
}

const watts = (w: number) => Math.round(w).toLocaleString("en-US");
const percent = (f: number) => `${(f * 100).toFixed(1)}%`;

export interface BankBar {
  /** Fan watts as a fraction of the bank. */
  fanFrac: number;
  /** Everything that is not fans, as a fraction of the bank. */
  restFrac: number;
  /** "13,000 of 19,200 W" */
  label: string;
  /** "67.7% of one bank" */
  shareLabel: string;
  /** "fans 1,600 W, 12.3% of the draw" */
  fanLabel: string;
}

/** The server's draw against one bank of supplies, fans split out. */
export function bankBar(powerWatts: number, fanWatts: number, bankWatts: number): BankBar {
  const total = Math.max(0, Math.min(powerWatts, bankWatts));
  const fan = Math.max(0, Math.min(fanWatts, total));
  const fanFrac = bankWatts > 0 ? fan / bankWatts : 0;
  const restFrac = bankWatts > 0 ? (total - fan) / bankWatts : 0;
  return {
    fanFrac,
    restFrac,
    label: `${watts(powerWatts)} of ${watts(bankWatts)} W`,
    shareLabel: `${percent(bankWatts > 0 ? powerWatts / bankWatts : 0)} of one bank`,
    fanLabel:
      powerWatts > 0
        ? `fans ${watts(fanWatts)} W, ${percent(fanWatts / powerWatts)} of the draw`
        : `fans ${watts(fanWatts)} W`,
  };
}
