// DCI-396 and DCI-398: the arithmetic behind the marks QueryPathView draws from
// the ledger and from the join plan. Pure, with no React and no DOM, so
// `npm test` runs it under Node against the backend's own figures.
import type { QueryState, SourceLedger } from "./types";

type Counters = Pick<QueryState, "rowsLeftAtSourceM" | "rowsMovedToEngineM">;
type Entry = Pick<SourceLedger, "id" | "name" | "rowsM" | "atRestGb" | "movedGb">;

export const fmtGb = (x: number) => x.toLocaleString("en-US", { maximumFractionDigits: 2 });
const fmtPct = (x: number) => x.toLocaleString("en-US", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

// Which sources the trace has read by this step. The engine builds its
// cumulative counters source by source in ledger order, and every row of a
// scanned source is either left behind or moved, so the two counters together
// say how far down the ledger the scan has got.
export function scannedSources(state: Counters | null, ledger: readonly Entry[]): Set<string> {
  const out = new Set<string>();
  if (!state) return out;
  const accounted = state.rowsLeftAtSourceM + state.rowsMovedToEngineM;
  let rows = 0;
  for (const s of ledger) {
    rows += s.rowsM;
    if (accounted < rows) break;
    out.add(s.id);
  }
  return out;
}

// A width per source, linear in the gigabytes it moved: the largest mover gets
// maxWidth, a scanned source never less than minWidth (its label carries the
// true number), and a source not yet scanned gets 0.
export function pipeWidths(
  ledger: readonly Entry[],
  scanned: ReadonlySet<string>,
  maxWidth: number,
  minWidth: number,
): Record<string, number> {
  const most = Math.max(0, ...ledger.map((s) => s.movedGb));
  const out: Record<string, number> = {};
  for (const s of ledger) {
    out[s.id] = !scanned.has(s.id) ? 0 : most > 0 ? Math.max(minWidth, (maxWidth * s.movedGb) / most) : minWidth;
  }
  return out;
}

// A source's share of every byte the query moved, in percent.
export function trafficShare(entry: Entry, ledger: readonly Entry[]): number {
  const all = ledger.reduce((sum, s) => sum + s.movedGb, 0);
  return all > 0 ? (100 * entry.movedGb) / all : 0;
}

export const leftGb = (entry: Entry) => Math.round((entry.atRestGb - entry.movedGb) * 100) / 100;

export interface StayHomeBar {
  total: number; // the bar's length: the table at rest, on the shared log scale
  left: number; // the part that never left the source
  moved: number; // the part that crossed the network
  leftGb: number;
  movedPct: number; // true share of the table that moved, for the label
}

// The bar beside a source. Its length is log10(1 + GB at rest) on a scale all
// sources share, because the tables span 20 GB to 4,800 GB. Inside the bar the
// split is the true share that moved, never drawn thinner than minSliver when
// anything moved, so a 1% slice stays visible and 100% fills the bar.
export function stayHomeBar(entry: Entry, maxAtRestGb: number, maxLen: number, minSliver: number): StayHomeBar {
  const scale = Math.log10(1 + Math.max(maxAtRestGb, entry.atRestGb));
  const total = scale > 0 ? (maxLen * Math.log10(1 + entry.atRestGb)) / scale : 0;
  const share = entry.atRestGb > 0 ? Math.min(1, entry.movedGb / entry.atRestGb) : 0;
  const moved = share >= 1 ? total : share > 0 ? Math.min(total, Math.max(minSliver, total * share)) : 0;
  return { total, left: total - moved, moved, leftGb: leftGb(entry), movedPct: 100 * share };
}

// The two lines written inside a source block.
export function sourceLines(entry: Entry, ledger: readonly Entry[], scanned: boolean): string[] {
  if (!scanned) return [`${fmtGb(entry.atRestGb)} GB at rest`];
  return [
    `${fmtGb(entry.movedGb)} GB moved, ${fmtPct(trafficShare(entry, ledger))}% of traffic`,
    `${fmtGb(leftGb(entry))} GB never left`,
  ];
}

// The pipe's tooltip and the sentence a screen reader hears for the source.
export function pipeTitle(entry: Entry, ledger: readonly Entry[], scanned: boolean): string {
  if (!scanned) return `${entry.name}: ${fmtGb(entry.atRestGb)} GB at rest, not read yet`;
  return (
    `${entry.name}: ${fmtGb(entry.movedGb)} GB moved, ` +
    `${fmtPct(trafficShare(entry, ledger))}% of all bytes moved; ` +
    `${fmtGb(leftGb(entry))} GB of ${fmtGb(entry.atRestGb)} GB never left the source`
  );
}

// The warehouse copy: how much of the dashed bar is filled, and its label.
export function ghostBar(copiedGb: number, ledger: readonly Entry[], len: number) {
  const whole = ledger.reduce((sum, s) => sum + s.atRestGb, 0);
  return {
    filled: whole > 0 ? (len * Math.min(copiedGb, whole)) / whole : 0,
    label: `${fmtGb(copiedGb)} of ${fmtGb(whole)} GB copied`,
  };
}

// DCI-398: the plan that ran, as two lengths. Both are linear and share their
// scale with the other seven plans, so switching plans changes the picture.
export interface JoinMarks {
  shuffledGb: number;
  buildGbPerWorker: number;
  maxShuffledGb: number;
  maxBuildGbPerWorker: number;
}

export function joinMarkSizes(m: JoinMarks, maxBand: number, minBand: number, barLen: number) {
  const band = m.maxShuffledGb > 0 ? Math.max(minBand, (maxBand * m.shuffledGb) / m.maxShuffledGb) : 0;
  const build = m.maxBuildGbPerWorker > 0 ? (barLen * m.buildGbPerWorker) / m.maxBuildGbPerWorker : 0;
  return { band, build: Math.min(barLen, build) };
}

export function joinMarksText(m: JoinMarks, workers: number): string {
  return (
    `The join moves ${fmtGb(m.shuffledGb)} GB between the ${workers} workers, ` +
    `and each holds ${fmtGb(m.buildGbPerWorker)} GB of hash tables.`
  );
}
