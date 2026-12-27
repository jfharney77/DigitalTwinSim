// DCI-138: the words and bar widths of the read-tail panel. Pure, so it can
// be tested under node (test/readTailChart.test.ts). Every p99 and load is
// the backend's (backend/app/readtail.py); nothing here computes a tail.
import type { ReadOption, ReadPlan, ReadTailResponse } from "./types.ts";

export const SLOW_LABELS: Record<string, string> = {
  none: "No slow nodes",
  reads: "2% of node reads slow",
  node: "One slow node",
};

export function planFor(
  resp: ReadTailResponse,
  load: number,
  slow: string,
): ReadPlan | undefined {
  return resp.plans.find((p) => p.slow === slow && Math.abs(p.load - load) < 1e-9);
}

export function loads(resp: ReadTailResponse): number[] {
  return [...new Set(resp.plans.map((p) => p.load))].sort((a, b) => a - b);
}

export function optionLabel(o: ReadOption): string {
  if (o.kind === "plain") return "Plain read, all 12 data fragments";
  const reads = o.extra === 1 ? "parity read" : "parity reads";
  return o.kind === "eager"
    ? `${o.extra} ${reads} at once`
    : `${o.extra} ${reads} if late`;
}

export function times(t: number): string {
  return `${t.toFixed(1)} T`;
}

export interface Bar {
  id: string;
  label: string;
  value: string;
  load: string;
  share: number; // bar width, 0 to 1 of the longest stable bar
  chosen: boolean;
  stable: boolean;
}

// One bar per option. Unstable options (load 1 or more) get no bar.
export function bars(plan: ReadPlan): Bar[] {
  const max = Math.max(...plan.options.map((o) => (o.stable && o.p99 ? o.p99 : 0)));
  return plan.options.map((o) => ({
    id: o.id,
    label: optionLabel(o),
    value: o.stable && o.p99 !== null ? times(o.p99) : "queue never drains",
    load: `load ${Math.round(o.load * 100)}%`,
    share: o.stable && o.p99 !== null ? o.p99 / max : 0,
    chosen: o.id === plan.choice,
    stable: o.stable,
  }));
}

export function headline(plan: ReadPlan): string {
  const chosen = plan.options.find((o) => o.id === plan.choice)!;
  if (chosen.kind === "plain") {
    return (
      `At ${Math.round(plan.load * 100)}% load no hedge helps: every option ` +
      `that adds reads loads the nodes more than it saves, so the plain read ` +
      `is best at ${times(plan.p99)}.`
    );
  }
  return (
    `At ${Math.round(plan.load * 100)}% load the plain read's p99 is ` +
    `${times(plan.plainP99)}. Best: ${optionLabel(chosen).toLowerCase()}, ` +
    `${times(plan.p99)}, with each node at ${Math.round(chosen.load * 100)}% load.`
  );
}

// The same p99 in milliseconds on each node type, at the estimated T.
export function msLine(resp: ReadTailResponse, plan: ReadPlan): string {
  const parts = Object.entries(resp.tSMs).map(
    ([kind, ms]) => `${kind} ${Math.round(plan.p99 * ms).toLocaleString("en-US")} ms (T = ${ms} ms)`,
  );
  return `Best p99 per node type, at an estimated T: ${parts.join(", ")}.`;
}

export function frameLine(resp: ReadTailResponse): string {
  const f = resp.frame;
  const one = f.options.find((o) => o.id === "eager-1")!;
  return (
    `The 4 MB frame touches ${f.width} fragment. Hedging it means ${one.issued} ` +
    `reads for one, ${Math.round(one.load * 100)}% load on every node, so it is read plainly.`
  );
}
