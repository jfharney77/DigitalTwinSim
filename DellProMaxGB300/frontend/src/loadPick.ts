// DCI-279: the two pure pieces of the load panel. Every figure is read from
// GET /api/load; nothing is computed here but which row is shown and how it
// is worded. Tests: frontend/test/loadPick.test.ts (`npm test`).
import type { LoadCase, LoadResponse } from "./types";

type Case = Pick<
  LoadCase,
  | "id"
  | "loader"
  | "layout"
  | "dropAfterCopy"
  | "loadSeconds"
  | "longestStage"
  | "longestLabel"
  | "longestSeconds"
  | "stages"
>;

// The row for the reader's three choices.
export function pickCase<C extends Case>(
  cases: C[],
  loader: string,
  layout: string,
  drop: boolean,
): C | undefined {
  return cases.find((c) => c.loader === loader && c.layout === layout && c.dropAfterCopy === drop);
}

export function seconds(s: number): string {
  return `${Math.round(s)} s`;
}

// "Longest wait before the first token: the boot, 90 s. The load is 42 s."
export function longestLine(c: Case): string {
  const boot = c.stages.find((s) => s.phase === "boot");
  if (c.longestStage === "map") {
    return `Longest wait before the first token: the model load, ${seconds(c.longestSeconds)}${
      boot ? `. The boot is ${seconds(boot.seconds)}.` : "."
    }`;
  }
  return `Longest wait before the first token: ${c.longestLabel.toLowerCase()}, ${seconds(
    c.longestSeconds,
  )}. The model load is ${seconds(c.loadSeconds)}.`;
}

// Each stage's share of the wait, for the bars.
export function stageShares(c: Case): { phase: string; label: string; seconds: number; frac: number }[] {
  const total = c.stages.reduce((n, s) => n + s.seconds, 0);
  return c.stages.map((s) => ({
    phase: s.phase,
    label: s.label,
    seconds: s.seconds,
    frac: total > 0 ? s.seconds / total : 0,
  }));
}

// One row per loader and layout: the time, and whether it fits with and
// without dropping pages.
export function tableRows(data: Pick<LoadResponse, "loaders" | "layouts"> & { cases: LoadCase[] }) {
  return data.loaders.flatMap((lo) =>
    data.layouts.map((la) => {
      const drop = pickCase(data.cases, lo.id, la.id, true)!;
      const keep = pickCase(data.cases, lo.id, la.id, false)!;
      return { id: `${lo.id}.${la.id}`, loader: lo.label, layout: la.label, drop, keep };
    }),
  );
}
