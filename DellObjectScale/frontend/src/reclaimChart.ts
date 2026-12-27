// TI-130: the words and the 32-cell chunk of the reclaim card. Pure, so it
// can be tested under node (test/reclaimChart.test.ts). Every figure comes
// from the backend's ReclaimResponse; nothing here computes a share or a TB.
import type { ReclaimResponse, ReclaimRow } from "./types.ts";

export const COLUMNS = 8;

export const PATTERN_LABELS: Record<string, string> = {
  random: "Deleted at random",
  "oldest-first": "Oldest deleted first",
};

export function rowFor(
  data: ReclaimResponse,
  fraction: number,
  pattern: string,
  threshold: number,
): ReclaimRow | undefined {
  return data.rows.find(
    (r) => r.fraction === fraction && r.pattern === pattern && r.threshold === threshold,
  );
}

export function fractions(data: ReclaimResponse): number[] {
  return [...new Set(data.rows.map((r) => r.fraction))];
}

// Which of a chunk's cells are dead. At random they are spread through the
// chunk; a chunk from the deleted run of an oldest-first delete is all dead.
export function cells(row: ReclaimRow, total: number): boolean[] {
  const dead =
    row.pattern === "random" ? row.typicalDead : row.fraction > 0 ? total : 0;
  // 13 and 32 share no factor, so this visits every cell once, spread out.
  return Array.from({ length: total }, (_, i) => (i * 13) % total < dead);
}

export function chunkCaption(row: ReclaimRow, total: number): string {
  const dead = cells(row, total).filter(Boolean).length;
  if (row.pattern === "random") {
    return `A typical chunk: ${dead} of ${total} objects dead, merged from ${row.mergeAtDead}.`;
  }
  return dead > 0
    ? `A chunk from the deleted run: all ${total} dead. Chunks outside the run are untouched.`
    : `No object deleted: all ${total} live.`;
}

export function tb(v: number): string {
  return `${v.toLocaleString("en-US", { maximumFractionDigits: 2 })} TB`;
}

export function statLines(row: ReclaimRow): { label: string; value: string }[] {
  return [
    { label: "raw deleted", value: tb(row.deletedRawTb) },
    { label: "raw freed", value: tb(row.rawFreedTb) },
    { label: "deleted but still held", value: tb(row.stuckRawTb) },
    { label: "raw held in all", value: tb(row.rawHeldTb) },
    { label: "chunks wholly dead", value: row.emptyChunks.toLocaleString("en-US") },
    { label: "chunks merged", value: row.mergedChunks.toLocaleString("en-US") },
    { label: "copied by reclamation", value: tb(row.copiedTb) },
    {
      label: "copy time before it all returns",
      value: row.copiedTb === 0 ? "none" : `${row.copyHours.toFixed(1)} h`,
    },
  ];
}
