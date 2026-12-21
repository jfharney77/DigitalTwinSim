// DCI-344: the wording around the dead-SuperNIC read-out. Pure: every number
// comes from backend/app/nicfault.py; this file only formats and names them.

export type ChoiceId = "degrade" | "spare" | "tray";

export const CHOICE_LABEL: Record<ChoiceId, string> = {
  degrade: "Run on seven ports until the window",
  spare: "Restart on a spare node now",
  tray: "Stop now for a GPU tray swap",
};

/** Job-hours, to one decimal: "2.4 h". Under six minutes reads in minutes. */
export function hours(x: number): string {
  if (x > 0 && x < 0.1) return `${Math.round(x * 60)} min`;
  return `${x.toFixed(1)} h`;
}

/** A share of one as a percentage: 0.2 -> "20.0%". */
export function percent(x: number): string {
  return `${(100 * x).toFixed(1)}%`;
}

/** What a break-even window means, in words. null: degraded never costs as
 * much as the alternative. 0: it costs more from the start. */
export function breakEvenText(h: number | null): string {
  if (h === null) return "never: nothing is lost on seven ports";
  if (h <= 0) return "at once: rebuilding already costs as much";
  return `after ${hours(h)}`;
}

/** One sentence naming the cheapest choice and why. */
export function verdict(a: {
  best: ChoiceId;
  lossRate: number;
  choices: { id: ChoiceId; costH: number; available: boolean }[];
}): string {
  const cost = (id: ChoiceId) => a.choices.find((c) => c.id === id)?.costH ?? 0;
  if (a.best === "degrade") {
    if (cost("degrade") === 0)
      return "Running on seven ports costs nothing until the window.";
    return `Running on seven ports until the window costs least: ${hours(cost("degrade"))} of job time.`;
  }
  if (a.best === "spare")
    return `Restarting on a spare node costs least: ${hours(cost("spare"))} against ${hours(cost("degrade"))} on seven ports.`;
  return `Stopping for the tray swap now costs least: ${hours(cost("tray"))} against ${hours(cost("degrade"))} on seven ports.`;
}
