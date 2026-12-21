// A countdown to the 20% hybrid floor. Mirrors duration_text in engine.py,
// shortened for readouts.
// Time since the first step of a clocked trace.
export function elapsedText(seconds: number): string {
  if (seconds < 60) return `${Math.round(seconds)} s`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min`;
  return `${Math.floor(minutes / 60)} h ${minutes % 60} min`;
}

export function shortDuration(minutes: number): string {
  if (minutes === 0) return "at 20% floor";
  if (minutes < 1) return "under 1 min";
  if (minutes < 120) return `${Math.round(minutes)} min`;
  return `${(minutes / 60).toFixed(1)} h`;
}
