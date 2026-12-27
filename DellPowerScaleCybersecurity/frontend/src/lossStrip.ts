// The arithmetic behind the file-loss strip on the map (DCI-226). Pure: no
// React. Every count comes from the trace and every time from the served
// `timing` block, so nothing here copies an engine constant.
import type { IncidentState, Timing } from "./types";

export const FILES_PER_CELL = 10;

/** Cells the strip fills for this many files; a part cell counts as one. */
export function cells(files: number, perCell: number = FILES_PER_CELL): number {
  return Math.ceil(files / perCell);
}

export interface Split {
  // Back from the older scheduled snapshot: the strip's first cells, since
  // these files were encrypted first.
  scheduled: number;
  // Back from the protective snapshot: the last cells.
  event: number;
  // Still encrypted.
  awaiting: number;
}

export function split(
  state: Pick<
    IncidentState,
    | "filesEncrypted"
    | "filesRestoredFromScheduledSnapshot"
    | "filesRestoredFromEventSnapshot"
    | "filesAwaitingRestore"
  >,
  perCell: number = FILES_PER_CELL,
): Split {
  const out = {
    scheduled: cells(state.filesRestoredFromScheduledSnapshot, perCell),
    event: cells(state.filesRestoredFromEventSnapshot, perCell),
    awaiting: cells(state.filesAwaitingRestore, perCell),
  };
  const filled = cells(state.filesEncrypted, perCell);
  if (out.scheduled + out.event + out.awaiting !== filled) {
    throw new Error(
      `strip split ${out.scheduled} + ${out.event} + ${out.awaiting} does not make ${filled} cells`,
    );
  }
  return out;
}

export interface Bracket {
  // Seconds on the trace clock at which the first file was encrypted.
  start: number;
  // Seconds after that the bracket reaches, stopped at the lockout.
  end: number;
  closed: boolean;
  // Seconds after the first file.
  ticks: { at: number; kind: "signal" | "snapshot" }[];
}

/** The lag bracket, or null before the detector has raised its signal. */
export function bracket(elapsedSeconds: number, timing: Timing): Bracket | null {
  const { t, firstEncrypted } = timing;
  if (elapsedSeconds < t.signal) return null;
  const end = Math.min(elapsedSeconds, t.lockout) - firstEncrypted;
  const ticks = (["signal", "snapshot"] as const)
    .map((kind) => ({ at: t[kind] - firstEncrypted, kind }))
    .filter((tick) => tick.at <= end);
  return { start: firstEncrypted, end, closed: elapsedSeconds >= t.lockout, ticks };
}
