// The arithmetic behind the power-cap page (DCI-253): which served row a
// choice names, the link that carries a choice, and the bars drawn on each
// processor. Pure; tested by test/capBars.test.ts against a fixture the
// backend keeps equal to GET /api/cap. No watt is computed here: every
// figure is read from a row the backend served.
import type { CapPolicy, CapState } from "./types.ts";

export type Workload = "even" | "interleaved" | "hot-shard";

export interface CapChoice {
  capWatts: number;
  policy: CapPolicy;
  workload: Workload;
}

export const WORKLOADS: { id: Workload; label: string }[] = [
  { id: "even", label: "Even load, NUMA-aware" },
  { id: "interleaved", label: "Even load, interleaved" },
  { id: "hot-shard", label: "Hot shard on socket 4, NUMA-aware" },
];

export const POLICIES: { id: CapPolicy; label: string }[] = [
  { id: "even", label: "Even" },
  { id: "by-load", label: "By load" },
];

export const DEFAULT_CHOICE: CapChoice = { capWatts: 1000, policy: "even", workload: "hot-shard" };

export function workloadOf(row: { load: string; placement: string }): Workload {
  if (row.load === "hot-shard") return "hot-shard";
  return row.placement === "interleaved" ? "interleaved" : "even";
}

// The caps the grid holds, ascending.
export function capsOf(grid: CapState[]): number[] {
  return [...new Set(grid.map((g) => g.capWatts))].sort((a, b) => a - b);
}

// The nearest cap the grid holds; ties go down.
export function snapCap(watts: number, caps: number[]): number {
  if (caps.length === 0) return watts;
  return caps.reduce((best, c) => (Math.abs(c - watts) < Math.abs(best - watts) ? c : best), caps[0]);
}

export function findRow(grid: CapState[], choice: CapChoice): CapState | null {
  return (
    grid.find(
      (g) => g.capWatts === choice.capWatts && g.policy === choice.policy && workloadOf(g) === choice.workload,
    ) ?? null
  );
}

// "#cap" opens the page; "#cap=1000,by-load,hot-shard" opens it on a choice.
export function parseCapHash(hash: string, caps: number[]): CapChoice | null {
  const m = hash.match(/^#cap=(\d+),(even|by-load),(even|interleaved|hot-shard)$/);
  if (!m) return null;
  return { capWatts: snapCap(Number(m[1]), caps), policy: m[2] as CapPolicy, workload: m[3] as Workload };
}

export function capHash(choice: CapChoice): string {
  return `#cap=${choice.capWatts},${choice.policy},${choice.workload}`;
}

export interface SocketBar {
  socket: number;
  // Both 0 to 1: the clock as a share of full clock, the watts as a share of
  // one socket's full watts.
  clock: number;
  watts: number;
  clockLabel: string;
  wattsLabel: string;
  hot: boolean;
  atFloor: boolean;
  // The socket whose service is the mix's pace.
  pacing: boolean;
}

export function socketBars(row: CapState, fullWatts: number): SocketBar[] {
  const perSocket = fullWatts / row.sockets.length;
  const heaviest = Math.max(...row.sockets.map((s) => s.loadShare));
  const slowest = Math.min(...row.sockets.map((s) => s.service));
  const uneven = row.sockets.some((s) => s.loadShare !== heaviest);
  return row.sockets.map((s) => ({
    socket: s.socket,
    clock: s.clockFraction,
    watts: Math.min(1, s.watts / perSocket),
    clockLabel: `${Math.round(s.clockFraction * 100)}%`,
    wattsLabel: `${Math.round(s.watts)} W`,
    hot: uneven && s.loadShare === heaviest,
    atFloor: s.atFloor,
    pacing: s.service <= slowest + 1e-9,
  }));
}

// The same cap and workload under the other policy, and what by-load gains.
export function versus(grid: CapState[], choice: CapChoice): { even: CapState; byLoad: CapState; gainPercent: number } | null {
  const even = findRow(grid, { ...choice, policy: "even" });
  const byLoad = findRow(grid, { ...choice, policy: "by-load" });
  if (!even || !byLoad) return null;
  return { even, byLoad, gainPercent: byLoad.byLoadGainPercent };
}

export function percent(share: number): string {
  return `${Math.round(share * 1000) / 10}%`;
}

// One sentence for the map's accessible description.
export function describe(row: CapState): string {
  const parts = row.sockets.map(
    (s) => `socket ${s.socket} at ${Math.round(s.clockFraction * 100)}% clock and ${Math.round(s.watts)} W`,
  );
  return (
    `Power cap ${row.capWatts.toLocaleString("en-US")} W on the processors, split ` +
    `${row.policy === "even" ? "evenly" : "by load"}: ${parts.join(", ")}. ` +
    `Service level ${row.serviceLevel}, ${percent(row.serviceOfUncapped)} of uncapped. Estimates.`
  );
}
