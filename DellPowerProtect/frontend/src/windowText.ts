// Wording for the replication-window counters (DCI-395). Pure, so
// test/windowText.test.ts can hold it to the backend's own labels.

// "20 min" under an hour, "6.3 h" from there up: the backend's rounding.
export function fmtOpen(hours: number): string {
  if (hours * 60 < 59.5) return `${Math.round(hours * 60)} min`;
  return `${Math.round(hours * 10) / 10} h`;
}

// What the map prints under the gap's name.
export function gapNote(open: boolean, hours?: number): string {
  if (!open) return "closed";
  return hours === undefined ? "open" : `open ${fmtOpen(hours)}`;
}

export function fmtTb(tb: number): string {
  return `${Math.round(tb * 100) / 100} TB`;
}
