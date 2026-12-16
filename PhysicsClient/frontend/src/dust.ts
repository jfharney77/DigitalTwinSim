// Dust on the vents and fins (TI-031): what the dial reads at a given second,
// and the sentence under it. Pure, so `node --test` runs it.

/** The airflow share dust is taking at time t: 0 once the vents are cleaned. */
export function dustAt(
  dustPct: number,
  events: { atS: number; action: string }[],
  t: number,
): number {
  return events.some((e) => e.action === "clean-filter" && e.atS <= t) ? 0 : dustPct;
}

/** What the dust cost, worded from the run's summary. */
export function dustCostPhrase(extraDb: number, lostW: number, cleaned: boolean): string {
  const noise =
    extraDb > 0 ? `${extraDb.toFixed(1)} dB louder`
    : extraDb < 0 ? `${(-extraDb).toFixed(1)} dB quieter, because the chips are cut so far`
    : "no louder";
  const watts =
    lostW > 0 ? `${lostW.toFixed(1)} W less reaching CPU, GPU and NPU`
    : "no watts lost";
  return `${cleaned ? "Last minute before cleaning" : "Last minute of the run"}, against the same run with clean vents: ${noise}, ${watts}.`;
}
