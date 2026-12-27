// Text and geometry for the drive-health panel (DCI-268). Pure: every number
// comes from GET /api/drive-health.

export const GRID = { cell: 40, gap: 6, left: 70, top: 26, bays: 15, nodes: 4 };
export const GRID_W = GRID.left + GRID.bays * (GRID.cell + GRID.gap) + 150;
export const GRID_H = GRID.top + GRID.nodes * (GRID.cell + GRID.gap) + 4;

export const STATE_NAME: Record<string, string> = {
  H: "clean",
  F: "flagged",
  G: "flag growing",
  S: "SmartFail running",
  R: "replaced",
};

/** Top-left corner of a drive's cell; index 0 is node 1, bay 1. */
export function cellAt(index: number): { x: number; y: number; node: number; bay: number } {
  const node = Math.floor(index / GRID.bays);
  const bay = index % GRID.bays;
  return {
    x: GRID.left + bay * (GRID.cell + GRID.gap),
    y: GRID.top + node * (GRID.cell + GRID.gap),
    node: node + 1,
    bay: bay + 1,
  };
}

/** One in so many, for a chance too small to read as a percentage. */
export function oneIn(p: number): string {
  if (p <= 0) return "never";
  const n = Number((1 / p).toPrecision(3));
  if (n >= 1e6) return `1 in ${(n / 1e6).toLocaleString("en-US", { maximumFractionDigits: 1 })} million`;
  return `1 in ${n.toLocaleString("en-US")}`;
}

export const pct1 = (p: number) => `${(p * 100).toFixed(p < 0.01 ? 2 : 1)}%`;

/** What the grid shows on one day, for a screen reader. */
export function daySummary(day: number, states: string, alarm: boolean, lot: string): string {
  const count = (c: string) => states.split(c).length - 1;
  const parts = ["F", "G", "S", "R"]
    .filter((c) => count(c) > 0)
    .map((c) => `${count(c)} ${STATE_NAME[c]}`);
  return (
    `Day ${day}: ${count("H")} of ${states.length} drives clean` +
    (parts.length ? `, ${parts.join(", ")}` : "") +
    `. ${alarm ? `Lot ${lot} is alarmed.` : "No lot is alarmed."}`
  );
}

export function cheapestSentence(u: number, name: string, cost: number, waitCost: number): string {
  const unit = u === 1 ? "one drive" : `${u} drives`;
  if (name === "Wait for failure") {
    return `Where an unplanned rebuild costs ${unit}, waiting is cheapest: ${cost.toFixed(2)} drives a year for the chassis.`;
  }
  return `Where an unplanned rebuild costs ${unit}, "${name.toLowerCase()}" is cheapest: ${cost.toFixed(2)} drives a year for the chassis, against ${waitCost.toFixed(2)} waiting.`;
}
