// A countdown to the 20% hybrid floor. Mirrors duration_text in engine.py,
// shortened for readouts.
export function shortDuration(minutes: number): string {
  if (minutes === 0) return "at 20% floor";
  if (minutes < 1) return "under 1 min";
  if (minutes < 120) return `${Math.round(minutes)} min`;
  return `${(minutes / 60).toFixed(1)} h`;
}
