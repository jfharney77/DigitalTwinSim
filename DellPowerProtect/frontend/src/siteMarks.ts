// Pure helpers for what SiteView draws on top of the regions during the
// lifecycle trace (DCI-391): the data path's hops, the written-over-kept
// stack on each Data Domain, and the Retention Lock badge. No React, no DOM:
// test/siteMarks.test.ts runs this file under node.

export type FlowPhase =
  | "idle"
  | "backup"
  | "dedupe"
  | "replicate"
  | "airgap"
  | "scan"
  | "attack"
  | "recover"
  | "restored";

export type HopKind = "backup" | "replicate" | "scan" | "restore";

export interface Hop {
  id: string;
  from: string;
  to: string;
  // A region the hop passes through and needs open (the air gap).
  via?: string;
  kind: HopKind;
}

// One hop per leg of the story. Backups go straight from the clients to the
// production Data Domain (DD Boost), with PPDM beside them, so the three
// backup hops all end on dd-prod. Both crossings of the gap join the two
// appliances; the rehearsal in the clean room is its own hop.
export const HOPS: readonly Hop[] = [
  { id: "backup-vm", from: "workload-vm", to: "dd-prod", kind: "backup" },
  { id: "backup-db", from: "workload-db", to: "dd-prod", kind: "backup" },
  { id: "backup-ppdm", from: "backup-server", to: "dd-prod", kind: "backup" },
  { id: "replicate", from: "dd-prod", to: "dd-vault", via: "gap", kind: "replicate" },
  { id: "scan", from: "dd-vault", to: "cybersense", kind: "scan" },
  { id: "restore-rehearse", from: "dd-vault", to: "recovery-host", kind: "restore" },
  { id: "restore", from: "dd-vault", to: "dd-prod", via: "gap", kind: "restore" },
];

const ORDER: readonly FlowPhase[] = [
  "idle", "backup", "dedupe", "replicate", "airgap", "scan", "attack", "recover", "restored",
];

const PHASE_KIND: Partial<Record<FlowPhase, HopKind>> = {
  backup: "backup",
  dedupe: "backup",
  replicate: "replicate",
  scan: "scan",
  recover: "restore",
};

const KIND_WORD: Record<HopKind, string> = {
  backup: "Backup",
  replicate: "Replication",
  scan: "Scan",
  restore: "Restore",
};

// A hop is lit when every region it touches is active and its kind is the
// one this phase moves. The second condition keeps the restore step from
// also lighting the replicate hop, which joins the same two appliances.
export function hopsLit(phase: FlowPhase, active: Iterable<string>): Set<string> {
  const on = new Set(active);
  const kind = PHASE_KIND[phase];
  const lit = new Set<string>();
  if (!kind) return lit;
  for (const hop of HOPS) {
    if (hop.kind !== kind) continue;
    if (!on.has(hop.from) || !on.has(hop.to)) continue;
    if (hop.via && !on.has(hop.via)) continue;
    lit.add(hop.id);
  }
  return lit;
}

// True from the step that arms Retention Lock on the vault copy.
export function locked(phase: FlowPhase): boolean {
  return ORDER.indexOf(phase) >= ORDER.indexOf("airgap");
}

// True from the step in which a copy first crosses.
export function vaultHasCopy(phase: FlowPhase): boolean {
  return ORDER.indexOf(phase) >= ORDER.indexOf("replicate");
}

export interface Stack {
  // Bar heights as fractions of the tallest bar the trace will draw.
  logical: number;
  stored: number;
  // "20 : 1", or "" when there is no written figure to divide.
  ratio: string;
}

// The written-over-kept pair at one shared scale. `logicalTb` may be null
// when only the kept figure is known (a vault that is partly synced).
export function stack(
  logicalTb: number | null,
  storedTb: number,
  maxLogicalTb = 520,
): Stack | null {
  if (!(storedTb > 0) || !(maxLogicalTb > 0)) return null;
  const clamp = (v: number) => Math.max(0, Math.min(1, v / maxLogicalTb));
  const known = logicalTb !== null && logicalTb > 0;
  return {
    logical: known ? clamp(logicalTb) : 0,
    stored: clamp(storedTb),
    ratio: known ? `${Math.round(logicalTb / storedTb)} : 1` : "",
  };
}

export interface Rect {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface Segment {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

// How far down the gap each crossing runs, so the two never overlap.
const VIA_LANE: Record<string, number> = { replicate: 0.42, restore: 0.62 };
const BREAK_HALF = 1.5; // half the closed gap's break, in map units

// The hop as line segments in the anatomy's own units, drawn from source to
// sink between the facing edges of the two rects. A hop through the gap is
// one segment when the gap is open and two with a break in the middle of
// the gap when it is closed. Null when a region is missing from the map.
export function hopSegments(
  hop: Hop,
  regions: readonly Rect[],
  open: boolean,
): Segment[] | null {
  const find = (id: string) => regions.find((r) => r.id === id);
  const a = find(hop.from);
  const b = find(hop.to);
  if (!a || !b) return null;
  const via = hop.via ? find(hop.via) : undefined;
  if (hop.via && !via) return null;

  const rightward = a.x + a.w <= b.x;
  const leftward = b.x + b.w <= a.x;
  if (!rightward && !leftward) {
    // Stacked or overlapping: centre to centre.
    return [{ x1: a.x + a.w / 2, y1: a.y + a.h / 2, x2: b.x + b.w / 2, y2: b.y + b.h / 2 }];
  }
  const x1 = rightward ? a.x + a.w : a.x;
  const x2 = rightward ? b.x : b.x + b.w;
  if (via) {
    const y = via.y + via.h * (VIA_LANE[hop.kind] ?? 0.5);
    if (open) return [{ x1, y1: y, x2, y2: y }];
    const mid = via.x + via.w / 2;
    const dir = rightward ? 1 : -1;
    return [
      { x1, y1: y, x2: mid - dir * BREAK_HALF, y2: y },
      { x1: mid + dir * BREAK_HALF, y1: y, x2, y2: y },
    ];
  }
  const top = Math.max(a.y, b.y);
  const bottom = Math.min(a.y + a.h, b.y + b.h);
  if (bottom > top) {
    const y = (top + bottom) / 2;
    return [{ x1, y1: y, x2, y2: y }];
  }
  return [{ x1, y1: a.y + a.h / 2, x2, y2: b.y + b.h / 2 }];
}

// "Backup: VMs & apps to Data Domain — production".
export function hopTitle(hop: Hop, labelOf: (id: string) => string): string {
  const across = hop.via ? `, across the open ${labelOf(hop.via).toLowerCase()}` : "";
  return `${KIND_WORD[hop.kind]}: ${labelOf(hop.from)} to ${labelOf(hop.to)}${across}`;
}

// One line for a screen reader: what is moving on this step, and the state
// of the vault copy. Empty phases still say that nothing is moving.
export function flowSummary(
  phase: FlowPhase,
  active: Iterable<string>,
  labelOf: (id: string) => string,
): string {
  const lit = hopsLit(phase, active);
  const moving = HOPS.filter((h) => lit.has(h.id)).map((h) => {
    const across = h.via ? `, across the open ${labelOf(h.via).toLowerCase()}` : "";
    return `${labelOf(h.from)} to ${labelOf(h.to)}${across}`;
  });
  const parts = [
    moving.length > 0 ? `Data moving: ${moving.join("; ")}.` : "No data is moving on the map.",
  ];
  if (!lit.has("replicate") && !lit.has("restore")) parts.push("The air gap is closed.");
  if (locked(phase)) parts.push("The vault copy is under Retention Lock.");
  return parts.join(" ");
}
