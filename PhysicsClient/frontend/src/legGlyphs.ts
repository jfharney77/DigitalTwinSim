// DCI-286: the drawing on "Results by engine". Pure, so `npm test` runs it
// without a DOM. Every number is the trace's; this file only scales bars and
// decides which row another row beats on every column.

export interface LegRow {
  engine: string;
  tokS: number;
  tokJEngine: number;
  tokJSystem: number;
  systemW: number;
  dba: number;
}

/** Rounding in the noise column should not decide a tag. */
export const DBA_TOLERANCE = 0.5;

/** One scale per column across all rows: the largest tok/s, and the largest
 *  tok/J at the engine (the efficiency bar's full length). */
export function barScales(rows: LegRow[]): { tokS: number; tokJ: number } {
  return {
    tokS: Math.max(0, ...rows.map((r) => r.tokS)),
    tokJ: Math.max(0, ...rows.map((r) => r.tokJEngine)),
  };
}

/** The share of the engine's tokens per joule that the rest of the machine
 *  takes: 1 - system / engine, between 0 and 1. */
export function platformShare(r: LegRow): number {
  if (r.tokJEngine <= 0) return 0;
  return Math.min(1, Math.max(0, 1 - r.tokJSystem / r.tokJEngine));
}

/** b is at least as good as a on all four columns and better on one. */
export function beats(b: LegRow, a: LegRow): boolean {
  const atLeast =
    b.tokS >= a.tokS && b.tokJSystem >= a.tokJSystem &&
    b.systemW <= a.systemW && b.dba <= a.dba + DBA_TOLERANCE;
  const strictly =
    b.tokS > a.tokS || b.tokJSystem > a.tokJSystem || b.systemW < a.systemW || b.dba < a.dba;
  return atLeast && strictly;
}

/** For each row, the engine that beats it (the fastest, if several), or null. */
export function beatenBy(rows: LegRow[]): Record<string, string | null> {
  const out: Record<string, string | null> = {};
  for (const a of rows) {
    const better = rows.filter((b) => b !== a && beats(b, a)).sort((x, y) => y.tokS - x.tokS);
    out[a.engine] = better.length ? better[0].engine : null;
  }
  return out;
}

/** The four comparisons behind a tag, for its tooltip. */
export function beatenTitle(a: LegRow, b: LegRow): string {
  const cmp = (x: number, y: number, digits: number, unit: string) =>
    `${x.toFixed(digits)} against ${y.toFixed(digits)} ${unit}`;
  return `${b.engine.toUpperCase()} against ${a.engine.toUpperCase()}: ` + [
    cmp(b.tokS, a.tokS, 1, "tok/s"),
    cmp(b.tokJSystem, a.tokJSystem, 2, "tok/J system"),
    cmp(b.systemW, a.systemW, 0, "W"),
    cmp(b.dba, a.dba, 1, "dB(A)"),
  ].join(", ");
}

export interface BarGeometry {
  /** Length of the tok/s bar. */
  speed: number;
  /** Full length of the efficiency bar: tok/J at the engine. */
  engine: number;
  /** Its solid part: tok/J of the whole system. */
  system: number;
}

/** Bar lengths for one row on a cell `width` px wide. */
export function barGeometry(
  r: LegRow, scales: { tokS: number; tokJ: number }, width: number,
): BarGeometry {
  const speed = scales.tokS > 0 ? (r.tokS / scales.tokS) * width : 0;
  const engine = scales.tokJ > 0 ? (r.tokJEngine / scales.tokJ) * width : 0;
  const system = Math.min(engine, scales.tokJ > 0 ? (r.tokJSystem / scales.tokJ) * width : 0);
  return { speed, engine, system };
}
