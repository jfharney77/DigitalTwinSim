// DCI-394: what protection costs. Pure helpers for the counters, the gauge
// band and the hash. Every figure comes from GET /api/overhead; nothing here
// knows a layout or a node size.
import type { OverheadLedgerRow, OverheadResponse } from "./types";

export const HAPPY_SCENARIO = "expand";

// #scenario=<id>, #step=N, #phase=<name>, alone or joined with "&".
export function scenarioFromHash(hash: string): string {
  const m = hash.match(/[#&]scenario=([a-z0-9-]+)/i);
  return m ? m[1] : HAPPY_SCENARIO;
}

export function stepFromHash(
  hash: string,
  states: { phase: string }[],
): number | null {
  if (states.length === 0) return null;
  const step = hash.match(/[#&]step=(\d+)(?:&|$)/);
  if (step) return Math.min(Number(step[1]), states.length - 1);
  const phase = hash.match(/[#&]phase=([a-z0-9_-]+)(?:&|$)/i);
  if (phase) {
    const i = states.findIndex((s) => s.phase === phase[1]);
    return i >= 0 ? i : null;
  }
  return null;
}

export function scenarioHash(id: string): string {
  return id === HAPPY_SCENARIO ? "" : `#scenario=${id}`;
}

// The priced row for one trace step under one scenario; null before the
// answer arrives, for an unknown scenario, or before the cluster forms.
export function ledgerRow(
  overhead: OverheadResponse | null,
  scenario: string,
  step: number,
): OverheadLedgerRow | null {
  const row = overhead?.ledgers[scenario]?.[step];
  return row && row.nodes > 0 ? row : null;
}

// Terabytes to at most one decimal, without a trailing ".0".
export function fmtTb(v: number): string {
  return String(Math.round(v * 10) / 10);
}

// Share of what is on disk that is protection, 0 to 1. With nothing written
// yet it is the pool layout's share, so the counters can still state it.
export function fecShare(row: OverheadLedgerRow | null): number {
  if (!row) return 0;
  if (row.onDiskTb > 0) return row.protectionTb / row.onDiskTb;
  const d = row.layoutData ?? 0;
  const f = row.layoutFec ?? 0;
  return d + f > 0 ? f / (d + f) : 0;
}

export function layoutText(row: OverheadLedgerRow | null): string {
  return row && row.layoutData !== null && row.layoutFec !== null
    ? `${row.layoutData} + ${row.layoutFec}`
    : "";
}

export function usableText(row: OverheadLedgerRow | null): string {
  return row ? `${fmtTb(row.usableTb)} TB (${layoutText(row)})` : "—";
}

// What to say when some files still sit at a narrower layout than the pool's.
export function staleNote(row: OverheadLedgerRow | null): string | null {
  if (!row || row.staleFileTb <= 0) return null;
  return (
    `${fmtTb(row.staleFileTb)} TB of files still at the earlier layout, ` +
    `so the cluster holds ${fmtTb(row.holdsAsLaidOutTb)} TB as laid out`
  );
}
