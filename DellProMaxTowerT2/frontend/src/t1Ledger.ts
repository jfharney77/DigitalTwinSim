// Pure helpers for the Pro Precision 7 T1 panel (DCI-297). No React.
export interface LedgerCell {
  allowanceWatts: number;
  refused: boolean;
  cpuPeakWatts: number;
  overBudgetWatts: number;
}

// One cell of the allowance table as plain words.
export function t1CellText(c: LedgerCell): string {
  const left = c.refused
    ? `${c.allowanceWatts} W left, under base power`
    : `${c.allowanceWatts} W left`;
  const over = c.overBudgetWatts > 0 ? `${c.overBudgetWatts} W over` : "fits";
  return `${left}; processor ${c.cpuPeakWatts} W, ${over}`;
}

export interface LedgerPreset {
  supplyName: string;
  cpuName: string;
  cpuTurboWatts: number | null;
  cardName: string;
  allowanceWatts: number;
  cell: LedgerCell | null;
}

// One listed build. Without a turbo figure only the allowance is stated.
export function t1PresetText(p: LedgerPreset): string {
  if (p.cell === null) {
    return `${p.supplyName}, ${p.cpuName}, ${p.cardName}: ${p.allowanceWatts} W left; its turbo figure was not read`;
  }
  return `${p.supplyName}, ${p.cpuName} (${p.cpuTurboWatts} W turbo), ${p.cardName}: ${t1CellText(p.cell)}`;
}
