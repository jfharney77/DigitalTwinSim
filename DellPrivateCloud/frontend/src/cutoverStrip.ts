// Layout for the cutover strip (DCI-329): time runs left to right, one row
// per lane, one block per virtual machine sized by its minutes. Pure
// arithmetic on the backend's schedule; nothing here decides a wave.
import type { CutoverPlan, CutoverSlot } from "./types.ts";

export const STRIP = { width: 1000, left: 58, right: 8, top: 24, row: 28, gap: 4, axis: 20 };

export interface StripBlock {
  slot: CutoverSlot;
  x: number;
  y: number;
  w: number;
  h: number;
  single: boolean;
  /** Hidden when the block is too narrow for its label. */
  label: string;
}

export interface StripBand {
  wave: number;
  x: number;
  w: number;
  title: string;
}

export function scale(plan: CutoverPlan): number {
  const span = Math.max(plan.totalMin, 1);
  return (STRIP.width - STRIP.left - STRIP.right) / span;
}

export function stripHeight(plan: CutoverPlan): number {
  return STRIP.top + plan.lanes * STRIP.row + STRIP.axis;
}

// About 6.2 units a character at the 11-unit type the strip uses.
const CHAR = 6.2;

export function blocks(plan: CutoverPlan): StripBlock[] {
  const k = scale(plan);
  return plan.slots.map((slot) => {
    const w = (slot.endMin - slot.startMin) * k - 2;
    return {
      slot,
      x: STRIP.left + slot.startMin * k + 1,
      y: STRIP.top + (slot.lane - 1) * STRIP.row + STRIP.gap / 2,
      w,
      h: STRIP.row - STRIP.gap,
      single: slot.instances === 1,
      label: slot.vm.length * CHAR + 6 <= w ? slot.vm : "",
    };
  });
}

export function bands(plan: CutoverPlan): StripBand[] {
  const k = scale(plan);
  return plan.waves.map((w) => ({
    wave: w.wave,
    x: STRIP.left + w.startMin * k,
    w: (w.endMin - w.startMin) * k,
    title: `Wave ${w.wave}: ${w.vms} machines, ${fmtMin(w.makespanMin)}`,
  }));
}

export function fmtMin(m: number): string {
  return `${Number.isInteger(m) ? m : m.toFixed(1)} min`;
}

/** "0 s", "43 min", "1 h 2 min". */
export function fmtSeconds(s: number): string {
  if (s === 0) return "0 s";
  if (s < 60) return `${s} s`;
  const m = Math.round(s / 60);
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`;
}

/** Do two blocks on one lane overlap? Used by the test, not the drawing. */
export function overlaps(a: StripBlock, b: StripBlock): boolean {
  return a.y === b.y && a.x < b.x + b.w && b.x < a.x + a.w;
}

/** The sentence a screen reader gets in place of the drawing. */
export function describe(plan: CutoverPlan, downtimeS: number, restartS: number): string {
  const waves = plan.waves
    .map((w) => `wave ${w.wave} has ${w.vms} machines and takes ${fmtMin(w.makespanMin)}`)
    .join("; ");
  return (
    `Cutover schedule on ${plan.lanes} lanes over ${fmtMin(plan.totalMin)}: ${waves}. ` +
    `No two instances of a service share a wave. Service downtime ${fmtSeconds(downtimeS)}; ` +
    `planned restarts of single machines ${fmtSeconds(restartS)}.`
  );
}
