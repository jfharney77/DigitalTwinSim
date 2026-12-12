// DCI-176: what leaves the machine with each part, drawn. Pure helpers for
// BoardView's "leaves with it" lens, the attachment marks and the memory bars.
//
// retireSet() mirrors engine.repair_ledger() in the backend. The duplicate is
// held to the backend by ledgerGlyphs.test.ts, against a table that
// repair_ledger() itself wrote (fixtures/ledger.json).

import type { BoardRegion, LaptopAnatomy, UpgradeState } from "./types";

export interface RetireSet {
  parts: string[];
  mainboard: boolean;
}

// A soldered part cannot leave alone: the board goes, and every soldered part
// with it. A module or a separate part leaves by itself.
export function retireSet(a: LaptopAnatomy, partId: string): RetireSet {
  const part = a.regions.find((r) => r.id === partId);
  if (!part) return { parts: [], mainboard: false };
  if (part.attach === "soldered") {
    return { parts: a.regions.filter((r) => r.attach === "soldered").map((r) => r.id), mainboard: true };
  }
  return { parts: [partId], mainboard: false };
}

export function lensTag(set: RetireSet): string {
  if (!set.mainboard) return "leaves alone";
  return `takes the mainboard and ${set.parts.length - 1} other parts`;
}

export type Mark =
  | { kind: "dot"; cx: number; cy: number; r: number }
  | { kind: "screw"; cx: number; cy: number; r: number }
  | { kind: "tab"; x: number; y: number; w: number; h: number };

const DOT_PITCH = 1.2;

// How the part is held, as glyphs in the anatomy's own units: a row of solder
// dots along the bottom edge, two screw heads at a module's short-edge
// midpoints, or a latch tab on the right edge.
export function attachMarks(r: BoardRegion): Mark[] {
  if (r.attach === "soldered") {
    const n = Math.max(2, Math.floor((r.w - 2) / DOT_PITCH));
    const span = Math.min((n - 1) * DOT_PITCH, r.w - 1);
    const step = span / (n - 1);
    const x0 = r.x + (r.w - span) / 2;
    return Array.from({ length: n }, (_, i) => ({ kind: "dot", cx: x0 + i * step, cy: r.y + r.h - 0.55, r: 0.28 }));
  }
  if (r.attach === "module") {
    const inset = 0.9;
    const at = (cx: number, cy: number): Mark => ({ kind: "screw", cx, cy, r: 0.6 });
    return r.h <= r.w
      ? [at(r.x + inset, r.y + r.h / 2), at(r.x + r.w - inset, r.y + r.h / 2)]
      : [at(r.x + r.w / 2, r.y + inset), at(r.x + r.w / 2, r.y + r.h - inset)];
  }
  return [{ kind: "tab", x: r.x + r.w - 2, y: r.y + r.h / 2 - 0.4, w: 2, h: 0.8 }];
}

export interface Bar {
  id: "installed" | "usable" | "paged";
  label: string;
  gb: number;
  share: number; // of maxGb, 0..1
}

export function memoryBars(s: UpgradeState, maxGb = 64): Bar[] {
  const bar = (id: Bar["id"], name: string, gb: number): Bar => ({
    id,
    label: `${name} ${gb} GB`,
    gb,
    share: Math.max(0, Math.min(1, gb / maxGb)),
  });
  return [
    bar("installed", "installed", s.installedMemoryGb),
    bar("usable", "usable", s.usableMemoryGb),
    bar("paged", "paged to disk", s.pagedToDiskGb),
  ];
}
