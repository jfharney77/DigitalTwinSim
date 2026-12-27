// Pure helpers for the chassis map, the capacity bars and the size planner:
// where each slot sits, what is written on it, how long each bar is, and
// which licence covers a size. No React, no DOM, so `npm test` (node --test)
// can run them.
import type { CapacityState, Rung, SlotFill } from "./types.ts";

export const SLOT_COUNT = 24;
export const MAX_RAW_TB = 504;

export interface SlotBox {
  index: number;
  x: number;
  y: number;
  w: number;
  h: number;
}

// The drives inside the slot blocks. The blocks run from x to x + w and each
// slot takes a 24th; the drive sits below the block's label.
export function slotBoxes(x: number, y: number, w: number, h: number): SlotBox[] {
  const pitch = w / SLOT_COUNT;
  return Array.from({ length: SLOT_COUNT }, (_, index) => ({
    index,
    x: x + index * pitch + 0.45,
    y: y + 3.6,
    w: pitch - 0.9,
    h: h - 5.8,
  }));
}

// What is written on one slot. Sizes are Dell's; the boot SSDs carry none,
// because Dell's documents differ on it.
export function slotText(fill: SlotFill, index: number): string {
  if (fill === "filler") return "blank";
  if (fill === "boot") return "SSD";
  if (fill === "cache") return index === 3 ? "3.84 TB" : "1.92 TB";
  return "12 TB";
}

// A customer drive past the first eight that the allowance does not count.
export function isIdle(state: CapacityState, index: number): boolean {
  return state.idleDrives > 0 && state.slots[index] === "customer" && index >= SLOT_COUNT - state.idleDrives;
}

// One sentence for a screen reader.
export function describeSlots(state: CapacityState): string {
  const filled = state.slots.filter((s) => s !== "filler").length;
  const idle = state.idleDrives > 0 ? ` ${state.idleDrives} of them add nothing yet.` : "";
  return (
    `${filled} of ${SLOT_COUNT} slots hold a drive; ${state.customerDrives} hold backups.${idle} ` +
    `Slot 3 is ${state.slotThreeFilled ? "filled" : "blank"}. ` +
    `${state.enclosures} of 3 enclosures fitted.`
  );
}

export interface Bar {
  id: "fitted" | "allowed" | "licensed" | "stored";
  label: string;
  tb: number;
  // 0 to 1 of the track, which is the largest build's raw terabytes.
  share: number;
}

export function capacityBars(state: CapacityState): Bar[] {
  const rows: [Bar["id"], string, number][] = [
    ["fitted", "Drives fitted", state.rawTb],
    ["allowed", "Allowed by Dell", state.allowedTb],
    ["licensed", "Licensed", state.licensedTb],
    ["stored", "Stored (example)", state.storedTb],
  ];
  return rows.map(([id, label, tb]) => ({ id, label, tb, share: tb / MAX_RAW_TB }));
}

// The smallest licence that covers `wanted` terabytes.
export function rungFor(wanted: number, ladder: readonly Rung[]): Rung | null {
  return ladder.find((r) => r.tb >= wanted) ?? null;
}

export interface Plan {
  rung: Rung;
  // Parts beyond the 24 TB build, in the order they are needed.
  parts: string[];
  // Licence steps from nothing to the rung.
  steps: number;
  unusedTb: number;
}

export function planFor(wanted: number, ladder: readonly Rung[]): Plan | null {
  const rung = rungFor(wanted, ladder);
  if (!rung) return null;
  const base = ladder[0];
  const parts: string[] = [];
  if (rung.slotThree) parts.push("3.84 TB cache SSD in slot 3");
  const drives = rung.customerDrives - base.customerDrives;
  if (drives > 0) parts.push(`${drives} more 12 TB drives`);
  if (rung.enclosures > 0) {
    parts.push(`${rung.enclosures} enclosure${rung.enclosures > 1 ? "s" : ""} of 12 x 8 TB`);
  }
  return {
    rung,
    parts,
    steps: ladder.filter((r) => r.tb <= rung.tb).length,
    unusedTb: rung.tb - wanted,
  };
}

export interface LadderCell {
  tb: number;
  x: number;
  w: number;
  // Which hardware allows it: 0 the smaller server, 1 the full one, 2 to 4
  // one to three enclosures.
  zone: number;
}

// Each licence step as a cell as wide as the terabytes it adds.
export function ladderCells(ladder: readonly Rung[], width: number): LadderCell[] {
  const max = ladder[ladder.length - 1].tb;
  return ladder.map((r) => ({
    tb: r.tb,
    x: ((r.tb - r.stepTb) / max) * width,
    w: (r.stepTb / max) * width,
    zone: r.slotThree ? 1 + r.enclosures : 0,
  }));
}
