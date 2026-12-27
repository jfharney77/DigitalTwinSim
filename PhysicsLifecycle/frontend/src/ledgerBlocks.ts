// DCI-091: the carbon ledger as entries, derived from the trace the engine
// already serves. Pure: no React, no DOM, no fetch. `npm test` runs it under
// node against traces saved from the engine (test/ledgerBlocks.test.ts).
//
// The engine keeps the ledger as two running totals. Every rise in the
// embodied total is one entry: a whole device when the device count rose with
// it, otherwise a replacement part, named from the log line of the same day.
// If the engine ever emits the entries itself, `ledgerBlocks` becomes a
// pass-through and the drawing does not change.
import type { LogEntry, SimState } from "./types";

export type LedgerBlock =
  | { kind: "device"; day: number; kg: number; n: number; label?: string } // nth device
  | { kind: "part"; day: number; kg: number; label: string } // port, battery, RAM
  | { kind: "use"; kg: number }; // one block, grows

/** The trace fields the ledger reads. A full SimState satisfies it. */
export type LedgerState = Pick<
  SimState,
  "tD" | "embodiedKgCum" | "useKgCum" | "totalCarbonKg" | "devicesConsumed"
>;

export type LedgerLog = Pick<LogEntry, "tD" | "message">;

/** The trace rounds every carbon figure to 0.1 kg. */
export const LEDGER_ROUNDING_KG = 0.1;

/** Label for a rise in embodied carbon that no log line names. */
export const UNNAMED_PART = "part";

const r1 = (v: number) => Math.round(v * 10) / 10;

type Crisis =
  | { kind: "part"; label: string; kg: number }
  | { kind: "device"; label: string };

// The two sentences engine.py's resolve() writes.
const PART_LINE = /^(.*?) — replaceable part fitted \(\+([0-9.]+) kgCO2e\)/;
const DEVICE_LINE = /^(.*?) — sealed design: whole-device replacement/;

function crisisLine(message: string): Crisis | null {
  const part = PART_LINE.exec(message);
  if (part) return { kind: "part", label: part[1], kg: Number(part[2]) };
  const device = DEVICE_LINE.exec(message);
  if (device) return { kind: "device", label: device[1] };
  return null;
}

/**
 * The ledger's entries up to and including trace index `upTo`: the first
 * device, then each part or whole device in the order it was bought, then
 * one use block. Their kg sum is `trace[upTo].totalCarbonKg` to within the
 * trace's 0.1 kg rounding. A run with no embodied carbon (the telecom
 * personality) has no ledger and returns [].
 */
export function ledgerBlocks(
  trace: readonly LedgerState[],
  log: readonly LedgerLog[],
  upTo: number,
): LedgerBlock[] {
  if (trace.length === 0) return [];
  const last = Math.max(0, Math.min(upTo, trace.length - 1));
  const first = trace[0];
  if (first.embodiedKgCum <= 0 && first.devicesConsumed <= 0) return [];

  const blocks: LedgerBlock[] = [
    { kind: "device", day: first.tD, kg: first.embodiedKgCum, n: 1 },
  ];
  let n = 1;
  for (let i = 1; i <= last; i++) {
    const prev = trace[i - 1];
    const cur = trace[i];
    const rise = r1(cur.embodiedKgCum - prev.embodiedKgCum);
    const newDevices = cur.devicesConsumed - prev.devicesConsumed;
    if (rise <= 0 && newDevices <= 0) continue;
    const day = cur.tD;
    const lines = log
      .filter((e) => e.tD === day)
      .map((e) => crisisLine(e.message))
      .filter((c): c is Crisis => c !== null);
    const partKg = r1(
      lines.reduce((sum, c) => sum + (c.kind === "part" ? c.kg : 0), 0),
    );
    const deviceLines = lines.filter((c) => c.kind === "device").length;
    // Two events on one day arrive as one rise. The day's log lines say how
    // to split it: each part line carries its own kg, and whatever is left
    // is shared by the devices bought that day.
    const splits =
      lines.length >= 2 &&
      deviceLines === newDevices &&
      (newDevices > 0 ? rise - partKg > 0 : Math.abs(rise - partKg) < 0.05);
    if (splits) {
      const perDevice = newDevices > 0 ? r1((rise - partKg) / newDevices) : 0;
      for (const c of lines) {
        if (c.kind === "part") {
          blocks.push({ kind: "part", day, kg: c.kg, label: c.label });
        } else {
          n += 1;
          blocks.push({ kind: "device", day, kg: perDevice, n, label: c.label });
        }
      }
    } else if (newDevices > 0) {
      const label = lines.length === 1 ? lines[0].label : undefined;
      for (let k = 0; k < newDevices; k++) {
        n += 1;
        blocks.push({ kind: "device", day, kg: r1(rise / newDevices), n, label });
      }
    } else {
      const label = lines.length === 1 ? lines[0].label : UNNAMED_PART;
      blocks.push({ kind: "part", day, kg: rise, label });
    }
  }
  blocks.push({ kind: "use", kg: trace[last].useKgCum });
  return blocks;
}

export function blocksTotalKg(blocks: readonly LedgerBlock[]): number {
  return r1(blocks.reduce((sum, b) => sum + b.kg, 0));
}

/** The letter drawn over a part's sliver: P, B or R, or + for an unnamed part. */
export function partLetter(label: string): string {
  if (/port/i.test(label)) return "P";
  if (/battery/i.test(label)) return "B";
  if (/\bRAM\b/i.test(label)) return "R";
  return "+";
}

// --- Crisis strip -----------------------------------------------------------

export type PinOutcome = "part" | "device" | "second-life" | "recycled";

export interface CrisisPin {
  day: number;
  outcome: PinOutcome;
  label: string;
}

export type StripState = LedgerState & Pick<SimState, "deviceAlive" | "onSecondLife">;

/**
 * Every crisis of the whole run and how it was paid for, plus the hand-off
 * day: the first day the device is on a second life, or the first day it is
 * no longer alive.
 */
export function crisisPins(
  trace: readonly StripState[],
  log: readonly LedgerLog[],
): CrisisPin[] {
  const pins: CrisisPin[] = [];
  for (const b of ledgerBlocks(trace, log, trace.length - 1)) {
    if (b.kind === "part") pins.push({ day: b.day, outcome: "part", label: b.label });
    if (b.kind === "device" && b.n > 1) {
      pins.push({ day: b.day, outcome: "device", label: b.label ?? `device ${b.n}` });
    }
  }
  const second = trace.find((s) => s.onSecondLife);
  const dead = trace.find((s) => !s.deviceAlive);
  if (second) {
    pins.push({ day: second.tD, outcome: "second-life", label: "refurbished for a second life" });
  }
  if (dead) pins.push({ day: dead.tD, outcome: "recycled", label: "recycled" });
  return pins.sort((a, b) => a.day - b.day);
}

// --- Bar geometry -----------------------------------------------------------

/** Without a compare run the axis is fixed, so bar length means the same thing on every run. */
export const FIXED_SCALE_KG = 1000;

/**
 * The axis length in kgCO2e. One run: fixed at 1,000 kg. Two runs loaded
 * together: the larger of their final totals, so both fit and lengths compare.
 */
export function ledgerScaleKg(finalTotalsKg: readonly number[]): number {
  if (finalTotalsKg.length < 2) return FIXED_SCALE_KG;
  return Math.max(...finalTotalsKg, 1);
}

export interface BarSegment {
  block: LedgerBlock;
  x: number; // from the bar's left end, in track units
  w: number;
}

export interface BarLayout {
  segments: BarSegment[];
  /** Drawn length of the whole bar, clipped to the track. */
  length: number;
  /** True when the total runs past the end of the axis. */
  overflow: boolean;
}

/** Lay the blocks end to end on a track `trackW` wide that spans `scaleKg`. */
export function barLayout(
  blocks: readonly LedgerBlock[],
  scaleKg: number,
  trackW: number,
): BarLayout {
  const perKg = trackW / scaleKg;
  const segments: BarSegment[] = [];
  let kg = 0;
  for (const block of blocks) {
    const x = Math.min(kg * perKg, trackW);
    kg += block.kg;
    const end = Math.min(kg * perKg, trackW);
    if (end > x) segments.push({ block, x, w: end - x });
  }
  return {
    segments,
    length: Math.min(kg * perKg, trackW),
    overflow: kg * perKg > trackW + 1e-9,
  };
}

/** Space labels at least `gap` apart, left to right, keeping their order. */
export function spreadLabels(centres: readonly number[], gap: number): number[] {
  const out: number[] = [];
  for (const c of centres) {
    out.push(out.length ? Math.max(c, out[out.length - 1] + gap) : c);
  }
  return out;
}

/** "total 440.5 kg ÷ 8.0 useful years = 55.1 kg per useful-year", read from the state. */
export function ledgerCaption(
  s: Pick<SimState, "totalCarbonKg" | "usefulYears" | "carbonPerUsefulYear">,
): string {
  return (
    `total ${s.totalCarbonKg.toFixed(1)} kg ÷ ${s.usefulYears.toFixed(1)} useful years` +
    ` = ${s.carbonPerUsefulYear.toFixed(1)} kg per useful-year`
  );
}
