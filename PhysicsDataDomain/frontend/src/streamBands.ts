import type { SimState } from "./types";

// Today's bytes as band widths on the pipeline map (DCI-051). One linear
// scale per run: the widest band is the run's largest backup. A band too
// thin to see is drawn at MIN_W and flagged, so the reader knows the
// picture is not to scale there. A log scale was rejected because it hides
// the ratio the twin teaches.

export const W_MAX = 4;
export const MIN_W = 0.4;
// Below this a stage removed next to nothing, and its label warns.
export const WARN_FACTOR = 1.05;

export interface Band {
  tb: number;
  width: number;
  notToScale: boolean;
}

export interface StreamBands {
  logical: Band;     // streams -> boost
  unique: Band;      // boost -> chunker: matched nothing stored
  novel: Band;       // chunker -> store: after local compression
  stranded: Band;    // old versions moved from the image into history
  reclaimed: Band;   // store -> cleaner
  dedupe: number | null;       // logical / unique
  compression: number | null;  // unique / novel
  dedupeWarn: boolean;
  compressionWarn: boolean;
}

function band(tb: number, maxLogical: number): Band {
  const raw = maxLogical > 0 ? (W_MAX * tb) / maxLogical : 0;
  if (tb <= 0) return { tb: 0, width: 0, notToScale: false };
  if (raw < MIN_W) return { tb, width: MIN_W, notToScale: true };
  return { tb, width: raw, notToScale: false };
}

function ratio(a: number, b: number): number | null {
  return a > 0 && b > 0 ? a / b : null;
}

export function streamBands(state: SimState | null, maxLogical: number): StreamBands {
  const s = state;
  const logical = s?.todaysLogicalTb ?? 0;
  const unique = s?.todaysUniqueLogicalTb ?? 0;
  const novel = s?.todaysNovelPhysicalTb ?? 0;
  const dedupe = ratio(logical, unique);
  const compression = ratio(unique, novel);
  return {
    logical: band(logical, maxLogical),
    unique: band(unique, maxLogical),
    novel: band(novel, maxLogical),
    stranded: band(s?.todaysStrandedTb ?? 0, maxLogical),
    reclaimed: band(s?.gcReclaimedTb ?? 0, maxLogical),
    dedupe,
    compression,
    dedupeWarn: dedupe !== null && dedupe < WARN_FACTOR,
    compressionWarn: compression !== null && compression < WARN_FACTOR,
  };
}

export function fmtFactor(f: number | null): string {
  if (f === null) return "×–";
  return f >= 100 ? `×${f.toFixed(0)}` : `×${f.toFixed(1)}`;
}
