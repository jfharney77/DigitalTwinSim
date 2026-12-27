// DCI-263: reading GET /api/spares. Pure: the panel's choices pick one of the
// backend's cases, and the sentences are built from that case's own numbers.
// No arithmetic on the model happens here.
import type { SpareCase, SpareCrossover, SpareRow } from "./types";

export function pickCase(
  cases: SpareCase[],
  rateId: string,
  repairHours: number,
  crews: number,
): SpareCase | null {
  return (
    cases.find(
      (c) => c.rateId === rateId && c.repairHours === repairHours && c.crews === crews,
    ) ?? null
  );
}

export const percent = (share: number, digits = 2): string =>
  `${(share * 100).toFixed(digits)}%`;

export function sparesText(spares: number): string {
  if (spares === 0) return "none held back";
  return spares === 1 ? "1 held back" : `${spares} held back`;
}

export function bestRow(c: SpareCase): SpareRow {
  return c.rows.find((r) => r.traysUsed === c.bestTraysUsed) ?? c.rows[0];
}

// One sentence for the chosen case: which layout does the most work, and
// what using every tray would give instead.
export function verdict(c: SpareCase): string {
  const best = bestRow(c);
  const all = c.rows[0];
  const head = `A job on ${best.traysUsed} trays, ${sparesText(best.spares)}, does the most work: ${percent(best.goodput)} of the rack.`;
  if (best.traysUsed === all.traysUsed) {
    const next = c.rows[1];
    return next
      ? `${head} Holding one back would give ${percent(next.goodput)}.`
      : head;
  }
  return `${head} Using all ${all.traysUsed} would give ${percent(all.goodput)}.`;
}

export function crossoverFor(
  crossovers: SpareCrossover[],
  rateId: string,
  crews: number,
  fromTrays: number,
): SpareCrossover | null {
  return (
    crossovers.find(
      (x) => x.rateId === rateId && x.crews === crews && x.fromTrays === fromTrays,
    ) ?? null
  );
}

export function crossoverText(x: SpareCrossover | null, trays: number): string {
  if (!x) return "";
  const nth = trays - x.toTrays === 1 ? "One spare" : "A second spare";
  if (x.repairHours === null) return `${nth} never pays within 2,000 hours.`;
  return `${nth} starts to pay once a tray takes about ${Math.round(x.repairHours)} hours to come back.`;
}
