// DCI-126: where the blast-radius marks go on the light-path map. Pure
// geometry and counting, no React, so `npm test` (node --test) can check it
// against a trace saved from the engine.
//
// What is drawn, and from which trace fields:
//   144 port ticks in the connector box, in 18 groups of 8 (one group per
//   laser module): lit, dark (`darkPorts`) or crossed (`crossedPorts`);
//   18 laser-module slots, the failed one hollow with an outline that drains
//   over the manual's 30-minute empty-slot limit (`slotEmptyMinutes`);
//   a bracket in the cage box spanning `cfPortsDown` ticks;
//   two loss bars on one dB scale, on the step that compares the two runs.
//
// Which ports sit behind which laser module or sub-assembly is the twin's
// reading (contiguous blocks, backend `engine.ports_of`). NVIDIA's manual maps
// each laser to one connector but publishes no slot-to-connector table.

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Tick extends Box {
  port: number; // 0 to 143
  group: number; // 0 to 17, the laser module the port depends on
}

export interface Slot extends Box {
  index: number; // 0 to 17; module number is index + 1
}

export type TickState = "idle" | "lit" | "dark" | "crossed";

// The fields of a trace step the marks are computed from.
export interface MarkState {
  phase: string;
  portsUp: number;
  portsDown: number;
  cfPortsDown: number;
  lasersLit: number;
  electricalLossDb: number;
  cfElectricalLossDb: number;
  slotEmptyMinutes: number;
  failedOsa: string | null;
  darkPorts: number[];
  crossedPorts: number[];
}

export const PORTS = 144;
export const GROUPS = 18; // laser modules, and so groups of ticks
export const TICKS_PER_GROUP = PORTS / GROUPS; // 8
export const GROUP_COLS = 3;
export const GROUP_ROWS = GROUPS / GROUP_COLS; // 6
const TICK_COLS = 4; // ticks across one group
const TICK_ROWS = TICKS_PER_GROUP / TICK_COLS; // 2

// NVIDIA's hardware manual (v1.6): a laser-module slot may not stay empty
// longer than this. The backend's copy is scenarios.SLOT_EMPTY_LIMIT_MINUTES;
// backend/tests/test_frontend_fixture.py keeps the two equal.
export const SLOT_EMPTY_LIMIT_MINUTES = 30;

// The only step that compares the two electrical runs.
export const LOSS_PHASE = "serdes";

// Room kept for the region's own label, and padding inside its outline, in
// the anatomy's units.
const HEADER = 3.5;
const PAD = 0.6;
// Space between groups; it is what makes 8 against 2 readable.
const GROUP_GAP_X = 0.5;
const GROUP_GAP_Y = 0.36;
const TICK_FILL_X = 0.74; // share of a tick's pitch that is ink
const TICK_FILL_Y = 0.76;

function grid(region: Box) {
  const x0 = region.x + PAD;
  const y0 = region.y + HEADER;
  const groupW = (region.w - 2 * PAD) / GROUP_COLS;
  const groupH = (region.h - HEADER - PAD) / GROUP_ROWS;
  return { x0, y0, groupW, groupH };
}

/** The outline of one group of eight ticks (or one slot's cell). */
export function groupBox(region: Box, group: number): Box {
  const { x0, y0, groupW, groupH } = grid(region);
  const col = group % GROUP_COLS;
  const row = Math.floor(group / GROUP_COLS);
  return {
    x: x0 + col * groupW + GROUP_GAP_X / 2,
    y: y0 + row * groupH + GROUP_GAP_Y / 2,
    w: groupW - GROUP_GAP_X,
    h: groupH - GROUP_GAP_Y,
  };
}

/** Horizontal distance from one tick to the next, for a box of this width. */
export function tickPitch(region: Box): number {
  return groupBox(region, 0).w / TICK_COLS;
}

/** 144 ticks, 18 groups of 4 x 2 in a 3 x 6 grid of groups, all inside `region`. */
export function tickLayout(region: Box): Tick[] {
  const ticks: Tick[] = [];
  for (let port = 0; port < PORTS; port++) {
    const group = Math.floor(port / TICKS_PER_GROUP);
    const i = port % TICKS_PER_GROUP;
    const g = groupBox(region, group);
    const px = g.w / TICK_COLS;
    const py = g.h / TICK_ROWS;
    ticks.push({
      port,
      group,
      x: g.x + (i % TICK_COLS) * px + (px * (1 - TICK_FILL_X)) / 2,
      y: g.y + Math.floor(i / TICK_COLS) * py + (py * (1 - TICK_FILL_Y)) / 2,
      w: px * TICK_FILL_X,
      h: py * TICK_FILL_Y,
    });
  }
  return ticks;
}

/** 18 slots, 3 x 6, inside `region`; slot k sits where tick group k does. */
export function slotLayout(region: Box): Slot[] {
  return Array.from({ length: GROUPS }, (_, index) => ({ index, ...groupBox(region, index) }));
}

/**
 * One state per port. A port is lit only when it is up: before the links
 * train every tick is idle (drawn as an outline), so the count of lit ticks
 * is `portsUp` and the count of dark plus crossed ticks is `portsDown`.
 */
export function tickStates(s: Pick<MarkState, "portsUp" | "darkPorts" | "crossedPorts">): TickState[] {
  const states: TickState[] = new Array(PORTS).fill(s.portsUp > 0 ? "lit" : "idle");
  for (const p of s.darkPorts) states[p] = "dark";
  for (const p of s.crossedPorts) states[p] = "crossed";
  return states;
}

/** The slot (0 to 17) whose ports are dark, or null. */
export function failedSlot(darkPorts: readonly number[]): number | null {
  return darkPorts.length ? Math.floor(Math.min(...darkPorts) / TICKS_PER_GROUP) : null;
}

/** The share of the empty-slot allowance left: 1 at 0 minutes, 0 at the limit. */
export function ringFraction(emptyMinutes: number, limit = SLOT_EMPTY_LIMIT_MINUTES): number {
  return Math.min(1, Math.max(0, 1 - emptyMinutes / limit));
}

/**
 * The line from a failed slot to the group of ticks it lights: out of the
 * slot's left edge, up the outside of both boxes, into the group's left edge.
 */
export function tieLine(els: Box, mpo: Box, slot: number): [number, number][] {
  const from = groupBox(els, slot);
  const to = groupBox(mpo, slot);
  const rail = Math.min(els.x, mpo.x) - 0.9;
  const y1 = from.y + from.h / 2;
  const y2 = to.y + to.h / 2;
  return [
    [from.x, y1],
    [rail, y1],
    [rail, y2],
    [to.x, y2],
  ];
}

export interface Bracket {
  ticks: Box[]; // the ports one failed pluggable module takes, as ghost ticks
  x1: number;
  x2: number;
  y: number; // the bracket's bar, just under the ticks
  drop: number; // length of the two end marks
}

/**
 * The pluggable build's loss, drawn in the cage box at the connector box's
 * own tick size: `cfPortsDown` ticks and a bracket spanning exactly them.
 * Null when nothing is down.
 */
export function bracket(cfPortsDown: number, region: Box): Bracket | null {
  if (cfPortsDown <= 0) return null;
  const pitch = tickPitch(region);
  const w = pitch * TICK_FILL_X;
  const h = w * 0.85;
  const x0 = region.x + PAD + GROUP_GAP_X / 2 + (pitch - w) / 2;
  const y = region.y + region.h - PAD - 1.5;
  const ticks = Array.from({ length: cfPortsDown }, (_, i) => ({ x: x0 + i * pitch, y, w, h }));
  const last = ticks[ticks.length - 1];
  return { ticks, x1: x0, x2: last.x + last.w, y: y + h + 0.35, drop: 0.3 };
}

export interface LossBars {
  unitsPerDb: number;
  real: Box; // solid: the package trace
  cf: Box; // dashed: the board trace that is not built
}

/**
 * Two bars on one dB scale, left-aligned so their lengths compare: the long
 * one along the bottom of the ghost trace, the short one just above it. The
 * scale is set so the long bar fills the ghost trace's width. Null unless
 * both losses are known.
 */
export function lossBars(db: number, cfDb: number, ghost: Box): LossBars | null {
  if (db <= 0 || cfDb <= 0) return null;
  const x = ghost.x + PAD;
  const unitsPerDb = (ghost.w - 2 * PAD) / Math.max(db, cfDb);
  const thick = 0.5;
  return {
    unitsPerDb,
    real: { x, y: ghost.y - 1.3, w: db * unitsPerDb, h: thick },
    cf: { x, y: ghost.y + ghost.h - PAD - thick + 0.2, w: cfDb * unitsPerDb, h: thick },
  };
}

/** Diagonal hatch segments clipped to `box`, for the failed sub-assembly. */
export function hatchLines(box: Box, spacing = 1): [number, number, number, number][] {
  const lines: [number, number, number, number][] = [];
  // Lines x - y = c, from the box's bottom-left corner side to its top-right.
  for (let c = -box.h + spacing / 2; c < box.w; c += spacing) {
    const xa = Math.max(0, c);
    const xb = Math.min(box.w, c + box.h);
    if (xb - xa < 0.05) continue;
    lines.push([box.x + xa, box.y + box.h - (xa - c), box.x + xb, box.y + box.h - (xb - c)]);
  }
  return lines;
}

export interface Marks {
  states: TickState[];
  slotsLit: boolean;
  failedSlot: number | null;
  ring: number; // 0 to 1, the failed slot's allowance left
  failedOsa: string | null;
  cfPortsDown: number;
  loss: { db: number; cfDb: number } | null;
}

// The one-port-dark hunt (TI-067): a dark port there does not mean a failed
// laser module. Only the step that pulls a module (``moduleswap``) does.
const HUNT_PHASES = ["porterror", "clean", "movefibre", "loopback", "verdict"];

/** The failed or pulled laser module's slot on this step, or null. */
export function slotFor(s: Pick<MarkState, "phase" | "darkPorts">): number | null {
  return HUNT_PHASES.includes(s.phase) ? null : failedSlot(s.darkPorts);
}

/** Everything the map draws for one step. */
export function marksFor(s: MarkState): Marks {
  const slot = slotFor(s);
  return {
    states: tickStates(s),
    slotsLit: s.lasersLit > 0,
    failedSlot: slot,
    ring: slot === null ? 0 : ringFraction(s.slotEmptyMinutes),
    failedOsa: s.failedOsa,
    cfPortsDown: s.cfPortsDown,
    loss:
      s.phase === LOSS_PHASE && s.electricalLossDb > 0 && s.cfElectricalLossDb > 0
        ? { db: s.electricalLossDb, cfDb: s.cfElectricalLossDb }
        : null,
  };
}

/**
 * One sentence per region for a screen reader, since the marks themselves
 * are decoration. Empty when the step has nothing to say about that region.
 */
export function regionSentence(kind: "faceplate" | "laser" | "engine" | "cages", s: MarkState): string {
  const dark = s.darkPorts.length;
  const crossed = s.crossedPorts.length;
  if (kind === "faceplate") {
    if (dark && HUNT_PHASES.includes(s.phase))
      return `${dark} of ${PORTS} ports dark, cause being traced`;
    if (dark)
      return `${dark} of ${PORTS} ports dark, swap within ${SLOT_EMPTY_LIMIT_MINUTES} minutes of the slot standing empty`;
    if (crossed) return `${crossed} of ${PORTS} ports down, with no faceplate repair that brings them back`;
    return s.portsUp > 0 ? `${s.portsUp} of ${PORTS} ports up` : "";
  }
  if (kind === "laser") {
    const slot = slotFor(s);
    if (slot === null) return "";
    const left = Math.max(0, SLOT_EMPTY_LIMIT_MINUTES - s.slotEmptyMinutes);
    const what = s.phase === "moduleswap" ? "pulled" : "failed";
    return `module ${slot + 1} of ${GROUPS} ${what}, ${left} of ${SLOT_EMPTY_LIMIT_MINUTES} empty-slot minutes left`;
  }
  if (kind === "engine") return crossed ? `failed, ${crossed} ports down` : "";
  return s.cfPortsDown ? `the same fault here would take ${s.cfPortsDown} ports` : "";
}
