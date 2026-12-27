// The "totals alone would need" cell of the comparison table. Pure: it
// formats two numbers the engine sent (Outcome.volumeBound and
// volumeBoundBy) and computes nothing about the packing.

export type BoundResource = "first" | "cores" | "memory" | "accelerators" | "power" | "spare";

const BY: Record<BoundResource, string> = {
  first: "",
  spare: "",
  cores: "by cores",
  memory: "by memory",
  accelerators: "by accelerator positions",
  power: "by watts",
};

export interface BoundRow {
  volumeBound: number;
  volumeBoundBy: BoundResource | null;
}

export function volumeBoundText(row: BoundRow): string {
  const n = row.volumeBound;
  if (!Number.isFinite(n) || n <= 0) return "nothing to place";
  const by = row.volumeBoundBy ? BY[row.volumeBoundBy] : "";
  const servers = `${n} server${n === 1 ? "" : "s"}`;
  return by ? `${servers}, ${by}` : servers;
}

// DCI-274. The two cells that say whether a count is proved the fewest. Pure:
// they format a row of GET /api/bounds and decide nothing.

export interface ProofRow {
  packedServers: number;
  boundServers: number;
  boundKind: "volume" | "big-item" | "none";
  boundResource: BoundResource | null;
  serversAboveBound: number;
  provedFewest: boolean;
}

const TOTAL: Record<BoundResource, string> = {
  first: "",
  spare: "",
  cores: "total cores",
  memory: "total memory",
  accelerators: "total accelerator positions",
  power: "total watts",
};

const EACH: Record<BoundResource, string> = {
  first: "",
  spare: "",
  cores: "the cores per workload",
  memory: "the memory per workload",
  accelerators: "the accelerator positions per workload",
  power: "the watts per workload",
};

// The telemetry line: "6, proved by the watts per workload".
export function fewestText(row: ProofRow | null | undefined): string {
  if (!row || row.boundKind === "none" || row.boundServers <= 0) return "nothing to place";
  if (!row.provedFewest) {
    return `at least ${row.boundServers}; ${row.packedServers} used, not proved fewest`;
  }
  const words = row.boundResource
    ? (row.boundKind === "big-item" ? EACH : TOTAL)[row.boundResource]
    : "";
  return words ? `${row.boundServers}, proved by ${words}` : `${row.boundServers}, proved`;
}

// The Servers cell of the comparison table. serverCount is the engine's
// count, which includes a spare where one is kept; the bound never does.
export function serversCellText(serverCount: number, row: ProofRow | null | undefined): string {
  if (!row || row.boundKind === "none") return String(serverCount);
  const spare = serverCount - row.packedServers;
  if (!row.provedFewest) {
    return `${serverCount} (bound ${row.boundServers}, not proved fewest)`;
  }
  if (spare > 0) return `${serverCount}: ${row.packedServers} is the fewest, plus a spare`;
  return `${serverCount}, the fewest`;
}
