// The arithmetic behind the watts drawn on the power map (DCI-206). Pure:
// every number comes from trace fields the backend already sends.

export const BUS_SCALE_W = 26; // the boot peak: the full width of the split bar
export const DIAL_HOURS = 8; // one turn of the "alone for" dial
export const LEDGER_SCALE_WH = 120;

export interface LoadStep {
  computeWatts: number;
  displayWatts: number;
  radioWatts: number;
  systemWatts: number;
}

export interface LedgerStep {
  systemWatts: number;
  deliveredWhTotal: number;
  leftBayPack: string | null;
  rightBayPack: string | null;
  leftBayDrawnWh: number;
  rightBayDrawnWh: number;
}

export type LoadKind = "cpu" | "display" | "radio";

export interface Segment {
  kind: LoadKind;
  name: string;
  watts: number;
  /** Fractions of the bar's full 26 W width. */
  start: number;
  width: number;
}

export function splitSegments(s: LoadStep): Segment[] {
  const parts: [LoadKind, string, number][] = [
    ["cpu", "compute", s.computeWatts],
    ["display", "display", s.displayWatts],
    ["radio", "radio", s.radioWatts],
  ];
  let start = 0;
  return parts.map(([kind, name, watts]) => {
    const width = watts / BUS_SCALE_W;
    const seg = { kind, name, watts, start, width };
    start += width;
    return seg;
  });
}

/** Watts as text: one decimal at most, no trailing ".0". */
export function watts(w: number): string {
  return `${Math.round(w * 10) / 10} W`;
}

export function busStroke(w: number): number {
  return 0.3 + (1.3 * Math.min(Math.max(w, 0), BUS_SCALE_W)) / BUS_SCALE_W;
}

/** Share of a turn the dial sweeps. */
export function aloneSweep(hours: number): number {
  return Math.min(Math.max(hours, 0), DIAL_HOURS) / DIAL_HOURS;
}

export function aloneText(hours: number): string {
  return `alone ${hours >= 10 ? Math.round(hours) : hours.toFixed(1)} h`;
}

export interface PackShare {
  pack: string;
  wh: number;
}

/** What each pack has delivered up to and including step ``i``. */
export function ledgerSegments(trace: LedgerStep[], i: number): PackShare[] {
  const shares: PackShare[] = [];
  const add = (pack: string | null, wh: number) => {
    if (pack === null || wh <= 0) return;
    const have = shares.find((x) => x.pack === pack);
    if (have) have.wh += wh;
    else shares.push({ pack, wh });
  };
  for (const s of trace.slice(0, i + 1)) {
    add(s.leftBayPack, s.leftBayDrawnWh);
    add(s.rightBayPack, s.rightBayDrawnWh);
  }
  return shares.sort((a, b) => a.pack.localeCompare(b.pack));
}

/** The step, and the hours into it, at which delivery passes what was
 *  installed at the start; null if it never does. */
export function crossesInstalledAt(
  trace: LedgerStep[],
  installedWh: number,
): { step: number; hours: number } | null {
  let before = 0;
  for (let i = 0; i < trace.length; i++) {
    const s = trace[i];
    if (s.deliveredWhTotal > installedWh + 1e-6 && s.systemWatts > 0) {
      return { step: i, hours: (installedWh - before) / s.systemWatts };
    }
    before = s.deliveredWhTotal;
  }
  return null;
}
