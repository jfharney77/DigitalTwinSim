// The arithmetic behind what the R860 draws about its two supplies: the fill
// on each supply, the one-supply line on the gauge, and the verdict table.
// Every input is a field of GET /api/feed; no number here is the twin's own.
// Pure and type-only, so `npm test` runs it under node.
import type { BuildId, FeedState, Line, SupplyRow, VerdictRow } from "./types";

export function watts(w: number): string {
  return `${w.toLocaleString("en-US")} W`;
}

export interface SupplyBar {
  supply: number;
  present: boolean;
  /** Watts this supply gives now, and what it can give at this voltage. */
  carried: number;
  output: number;
  /** 0 to 1 of its output. */
  fill: number;
  /** Nothing is left: the build asks for at least what is present. */
  full: boolean;
}

/** One bar per supply bay. The supplies present share the load equally; the
 * one that is pulled is always the highest-numbered. */
export function supplyBars(s: FeedState, bays: number): SupplyBar[] {
  return Array.from({ length: bays }, (_, i) => {
    const present = i < s.suppliesPresent;
    const carried = present ? s.perSupplyWatts : 0;
    return {
      supply: i + 1,
      present,
      carried,
      output: s.singleSupplyWatts,
      fill: s.singleSupplyWatts > 0 ? Math.min(1, carried / s.singleSupplyWatts) : 0,
      full: present && carried >= s.singleSupplyWatts,
    };
  });
}

export const LINE_RANGE: Record<Line, string> = {
  high: "200 to 240 V",
  low: "100 to 120 V",
};

/** The build against one supply and against the pair, as shares of the axis. */
export function gauge(s: FeedState, axisWatts: number) {
  const at = (w: number) => Math.min(1, w / axisWatts);
  return {
    sourced: at(s.sourcedWatts),
    build: at(s.buildWatts),
    one: at(s.singleSupplyWatts),
    pair: at(2 * s.singleSupplyWatts),
    verdict: s.redundantAtThisVoltage
      ? `one supply carries it, ${watts(s.headroomWatts)} spare`
      : `one supply is ${watts(-s.headroomWatts)} short`,
  };
}

/** What one supply gives on each kind of outlet, with the build's load on the
 * same axis. ``output`` is null where Dell does not rate the supply. */
export function byOutlet(s: FeedState, supplies: readonly SupplyRow[]) {
  const row = supplies.find((r) => r.id === s.supplyId);
  return (["high", "low"] as const).map((line) => {
    const output = row ? (line === "high" ? row.highLineWatts : row.lowLineWatts) : null;
    return { line, output, here: line === s.line, carries: output !== null && output >= s.buildWatts };
  });
}

/** One sentence for the map's accessible name. */
export function describeState(s: FeedState): string {
  const present = s.suppliesPresent === 1 ? "One supply" : "Two supplies";
  const load =
    s.demandWatts === 0
      ? "the build is not running yet"
      : s.shortfallWatts > 0
        ? `the build asks for ${watts(s.demandWatts)} and ${watts(s.shortfallWatts)} of it has no supply`
        : `${s.suppliesPresent === 1 ? "it gives" : "each gives"} ${watts(s.perSupplyWatts)} of ${watts(s.singleSupplyWatts)}`;
  return `${present} on a ${LINE_RANGE[s.line]} feed; ${load}.`;
}

/** What a verdict cell says. */
export function verdictText(v: VerdictRow): string {
  if (!v.rated || v.headroomWatts === null) return "not rated";
  return v.redundant ? `yes, ${watts(v.headroomWatts)} spare` : `no, ${watts(-v.headroomWatts)} short`;
}

/** How far the estimated parts could move before the cell changes. */
export function flipText(v: VerdictRow): string {
  const f = v.estimateScaleAtFlip;
  if (f === null) return "";
  if (f <= 0) return "no estimate changes it";
  return `flips at ${f.toFixed(2)} × the estimates`;
}

export function verdictAt(
  matrix: readonly VerdictRow[],
  build: BuildId,
  supplyId: string,
  line: Line,
): VerdictRow | undefined {
  return matrix.find((v) => v.build === build && v.supplyId === supplyId && v.line === line);
}
