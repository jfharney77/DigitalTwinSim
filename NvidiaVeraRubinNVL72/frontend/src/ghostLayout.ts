// DCI-111: where the cabled counterfactual's cables and hoses are drawn on
// the tray map. Pure geometry, no DOM, so `node --test` can check it.
//
// The routing is stylised. NVIDIA's MGX 1.2 specification draws the midplane
// tray and not a cabled one, so a strand here says two things only: how many
// cables or hoses the engine counted for that join (`cfGhosts`), and which
// module and which assembly they would run between. Nothing about its path
// is a claim.

export interface GhostBox {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
  inTray?: boolean;
}

export interface GhostJoin {
  id: string;
  source: string;
  target: string;
  scope: string;
}

export interface GhostAnatomy {
  regions: GhostBox[];
  connections: GhostJoin[];
}

export interface GhostCount {
  connection: string;
  kind: "cable" | "hose";
  count: number;
}

export interface Pt {
  x: number;
  y: number;
}

export interface GhostPath {
  // Unique per strand: connection, kind and strand index.
  id: string;
  connection: string;
  module: string;
  kind: "cable" | "hose";
  points: Pt[];
}

// Parallel strands of one ghost sit this far apart, in the anatomy's units.
export const STRAND_GAP = 0.4;
// How far into the module a strand starts, and how far into the assembly it
// bends and ends. Short of the assembly's own label, which runs up its middle.
const MAX_DEPTH = 9;
const BEND_IN = 0.75;
const END_IN = 1.55;
// Loose strands beside a pulled module: clear of its edge, one row each.
const LOOSE_CLEAR = 1.0;
const LOOSE_ROW = 0.6;

const EPS = 1e-6;

interface Seat {
  s: GhostBox;
  t: GhostBox;
  // +1 when the assembly is to the module's right, -1 to its left.
  dir: 1 | -1;
  edgeX: number;
  slot: number;
  slots: number;
}

// A module's seat against the assembly: the edge the two rectangles share and
// this join's slot along it, in ledger order, as TrayView's mate marks use.
function seat(anatomy: GhostAnatomy, connection: string): Seat | null {
  const c = anatomy.connections.find((o) => o.id === connection);
  if (!c || c.scope !== "internal") return null;
  const s = anatomy.regions.find((r) => r.id === c.source);
  const t = anatomy.regions.find((r) => r.id === c.target);
  if (!s || !t) return null;
  let dir: 1 | -1;
  if (Math.abs(s.x + s.w - t.x) < EPS) dir = 1;
  else if (Math.abs(t.x + t.w - s.x) < EPS) dir = -1;
  else return null; // this drawing only seats modules side by side
  const mine = anatomy.connections.filter(
    (o) => o.scope === "internal" && o.source === c.source && o.target === c.target,
  );
  return { s, t, dir, edgeX: dir === 1 ? t.x : t.x + t.w, slot: mine.indexOf(c), slots: mine.length };
}

// The y of this join's blind-mate mark on the shared edge.
function mateY(k: Seat): number {
  return k.s.y + (k.s.h * (k.slot + 0.5)) / k.slots;
}

function depth(k: Seat): number {
  return Math.min(k.s.w * 0.4, MAX_DEPTH);
}

/** One path per strand: from inside the module, across the shared edge, one
 * dog-leg inside the assembly, ending beside the blind mate that replaced it.
 * A ghost with `count` n gives n parallel strands `STRAND_GAP` apart, and a
 * module's cable and hose leave it at different heights, so no two cross. */
export function ghostPaths(anatomy: GhostAnatomy, ghosts: GhostCount[]): GhostPath[] {
  const out: GhostPath[] = [];
  for (const g of ghosts) {
    const k = seat(anatomy, g.connection);
    if (!k) continue;
    const ye = mateY(k);
    const yc = k.s.y + k.s.h / 2;
    // Start nearer the module's middle than the mate, so the strand has a
    // visible jog and stays off the module's label along its top.
    const ys = ye + (yc - ye) * 0.55;
    const jogUp = ye < ys;
    const xs = k.edgeX - k.dir * depth(k);
    const xe = k.edgeX + k.dir * Math.min(END_IN, k.t.w * 0.3);
    const xb = k.edgeX + k.dir * Math.min(BEND_IN, k.t.w * 0.15);
    for (let i = 0; i < g.count; i++) {
      const o = (i - (g.count - 1) / 2) * STRAND_GAP;
      // Nest the bends so parallel strands stay parallel round the corner.
      const bx = xb + o * k.dir * (jogUp ? 1 : -1);
      out.push({
        id: `${g.connection}:${g.kind}:${i}`,
        connection: g.connection,
        module: k.s.id,
        kind: g.kind,
        points: [
          { x: xs, y: ys + o },
          { x: bx, y: ys + o },
          { x: bx, y: ye + o },
          { x: xe, y: ye + o },
        ],
      });
    }
  }
  return out;
}

function trayBox(anatomy: GhostAnatomy) {
  const tray = anatomy.regions.filter((r) => r.inTray);
  return {
    y0: Math.min(...tray.map((r) => r.y)),
    y1: Math.max(...tray.map((r) => r.y + r.h)),
  };
}

// Which side of a module is nearer the tray's edge: the loose strands and the
// label go there, in the strip the tray leaves empty.
function above(anatomy: GhostAnatomy, s: GhostBox): boolean {
  const { y0, y1 } = trayBox(anatomy);
  return s.y + s.h / 2 < (y0 + y1) / 2;
}

/** The strands of a module that is out of the tray: straight, unconnected,
 * laid in rows beside the bay it came from. */
export function loosePaths(anatomy: GhostAnatomy, ghosts: GhostCount[]): GhostPath[] {
  const out: GhostPath[] = [];
  const rows = new Map<string, number>();
  for (const g of ghosts) {
    const k = seat(anatomy, g.connection);
    if (!k) continue;
    const up = above(anatomy, k.s);
    const x0 = k.edgeX - k.dir * depth(k);
    const x1 = k.edgeX - k.dir * 0.8;
    for (let i = 0; i < g.count; i++) {
      const row = rows.get(k.s.id) ?? 0;
      rows.set(k.s.id, row + 1);
      const y = up
        ? k.s.y - LOOSE_CLEAR - row * LOOSE_ROW
        : k.s.y + k.s.h + LOOSE_CLEAR + row * LOOSE_ROW;
      out.push({
        id: `${g.connection}:${g.kind}:${i}`,
        connection: g.connection,
        module: k.s.id,
        kind: g.kind,
        points: [
          { x: x0, y },
          { x: x1, y },
        ],
      });
    }
  }
  return out;
}

export interface GhostLabel {
  module: string;
  x: number;
  y: number;
  anchor: "start" | "end";
  text: string;
}

export const LABEL_SIZE = 1.3;

/** "2 cables, 2 hoses to undo", beside the module the swap touches. `loose`
 * is how many loose rows are drawn there (none once the module is back). */
export function disturbedLabel(
  anatomy: GhostAnatomy,
  ghosts: GhostCount[],
  loose: number,
): GhostLabel | null {
  const first = ghosts.map((g) => seat(anatomy, g.connection)).find((k) => k);
  if (!first) return null;
  const n = (kind: "cable" | "hose") =>
    ghosts.filter((g) => g.kind === kind).reduce((a, g) => a + g.count, 0);
  const plural = (v: number, word: string) => `${v} ${word}${v === 1 ? "" : "s"}`;
  const clear = LOOSE_CLEAR + Math.max(loose - 1, 0) * LOOSE_ROW + (loose ? 0.7 : -0.2);
  const up = above(anatomy, first.s);
  return {
    module: first.s.id,
    x: first.edgeX - first.dir * 1.6,
    y: up ? first.s.y - clear : first.s.y + first.s.h + clear + LABEL_SIZE * 0.75,
    anchor: first.dir === 1 ? "end" : "start",
    text: `${plural(n("cable"), "cable")}, ${plural(n("hose"), "hose")} to undo`,
  };
}

export type MateState = "open" | "unverified" | "verified" | "remade";

/** What a blind-mate mark shows. `unverified` is undefined on pages with no
 * trace, where a made mate is simply drawn made. */
export function mateState(
  id: string,
  mated: ReadonlySet<string> | undefined,
  unverified: ReadonlySet<string> | undefined,
  remade: boolean,
): MateState {
  if (!(mated?.has(id) ?? false)) return "open";
  if (!unverified || !unverified.has(id)) return "verified";
  return remade ? "remade" : "unverified";
}

export function strandCount(ghosts: GhostCount[], kind: "cable" | "hose"): number {
  return ghosts.filter((g) => g.kind === kind).reduce((a, g) => a + g.count, 0);
}
