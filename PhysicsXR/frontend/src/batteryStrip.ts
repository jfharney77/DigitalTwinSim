// Pure geometry for the -48 V battery strip (TI-042): a voltage axis with the
// two shutdown thresholds and the stranded band between them. The thresholds
// and the dropout voltage come from the engine's summary; nothing is
// recomputed here.

export interface StripScale {
  lo: number;
  hi: number;
  x: (volts: number) => number;
}

export function stripScale(dropoutV: number, width: number): StripScale {
  const lo = 36;
  const hi = Math.max(52, Math.ceil(dropoutV) + 1);
  return {
    lo,
    hi,
    x: (v) => ((Math.min(hi, Math.max(lo, v)) - lo) / (hi - lo)) * width,
  };
}

/** The stranded band in volts at the battery, or null when the disconnect
 *  opens before the supply drops out. */
export function strandedBand(dropoutV: number, disconnectV: number): [number, number] | null {
  return dropoutV > disconnectV ? [disconnectV, dropoutV] : null;
}

export function strandedSentence(dropoutV: number, disconnectV: number, pct: number): string {
  return strandedBand(dropoutV, disconnectV)
    ? `Stranded at this load: ${pct.toFixed(1)}% of the battery, between ` +
        `${disconnectV.toFixed(0)} V and ${dropoutV.toFixed(1)} V.`
    : "Nothing stranded: the disconnect opens before the supply drops out.";
}
