// Who holds the wheel, as plain numbers: one chapter per trace step for the
// authority ribbon, the command hold as metres of road, and the standby's
// unused compute. Pure, so it is tested under Node (test/authorityGlyphs.test.ts)
// and AuthorityLedger only draws it. Every figure comes from the trace.
import type { DriveState } from "./types";

export type Holder = "a" | "b" | "held" | "nobody" | "vehicle";

export interface Chapter {
  step: number;
  holder: Holder | null; // null: nothing has elapsed yet
  ms: number;
  label: string; // the duration
}

// The ledger's columns, in the order a drive fills them.
const COLUMNS: [Holder, (s: DriveState) => number][] = [
  ["nobody", (s) => s.authorityMsNobody],
  ["a", (s) => s.authorityMsA],
  ["held", (s) => s.authorityMsHeld],
  ["b", (s) => s.authorityMsB],
  ["vehicle", (s) => s.authorityMsVehicle ?? 0],
];

export function formatMs(ms: number): string {
  return ms < 1000
    ? `${ms} ms`
    : `${(ms / 1000).toLocaleString("en-US", { maximumFractionDigits: 3 })} s`;
}

const chapter = (step: number, holder: Holder | null, ms: number): Chapter => ({
  step,
  holder,
  ms,
  label: formatMs(ms),
});

// The chapters up to the cursor. A step's holder is the one column that grew on
// it. A trace that starts mid-drive (the double fault) opens with its ledger
// already filled, so step 0 gives one chapter per column it brings with it.
export function chapters(trace: DriveState[], cursor: number): Chapter[] {
  const out: Chapter[] = [];
  trace.slice(0, cursor + 1).forEach((state, i) => {
    const grown = COLUMNS.map(
      ([holder, read]) => [holder, read(state) - (i ? read(trace[i - 1]) : 0)] as const,
    ).filter(([, ms]) => ms !== 0);
    if (i > 0 && grown.length > 1) {
      throw new Error(`step ${state.step}: two ledger columns grew`);
    }
    if (grown.length === 0) out.push(chapter(state.step, null, 0));
    for (const [holder, ms] of grown) out.push(chapter(state.step, holder, ms));
  });
  return out;
}

// NVIDIA publishes no vehicle, so the car drawn beside the hold is ours.
export const ILLUSTRATIVE_CAR_METRES = 4.8;

export function holdStrip(speedKph: number, holdMs: number): { metres: number; carMetres: number } {
  return { metres: ((speedKph / 3.6) * holdMs) / 1000, carMetres: ILLUSTRATIVE_CAR_METRES };
}

// The hold so far: its length from the trace, at the speed the car was doing
// when the hold began. Null before any command has been held.
export function holdAt(
  trace: DriveState[],
  cursor: number,
): { speedKph: number; holdMs: number; stopMetres: number } | null {
  const now = trace[cursor];
  if (!now || now.handoverGapMs <= 0) return null;
  const first = trace.find((s) => s.handoverGapMs > 0)!;
  return {
    speedKph: first.speedKph,
    holdMs: now.handoverGapMs,
    stopMetres: now.fallbackStopMetres ?? 0,
  };
}

// The standby's computed-and-unused time, against the longest it gets.
export function shadowBar(trace: DriveState[], cursor: number): { fraction: number; ms: number } {
  const longest = Math.max(0, ...trace.map((s) => s.shadowMs));
  const ms = trace[cursor]?.shadowMs ?? 0;
  return { fraction: longest > 0 ? ms / longest : 0, ms };
}

// On a narrow screen only the last five chapters stay.
export const COMPACT_CHAPTERS = 5;
