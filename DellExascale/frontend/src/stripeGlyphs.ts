// DCI-356: the one question and the four pipes, as plain numbers. Everything
// here is a function of one trace step and the anatomy the backend serves;
// no rate and no coordinate is typed in that the trace or the map already
// carries. Pure, and imports types only, so it is tested under Node.
//
// Points are in the anatomy's own units (PlatformView adds its margin), and
// every polyline runs in the direction the data travels.

import type { DataPhase, DataState, PlatformAnatomy, PlatformRegion } from "./types";

export type Direction = "read" | "write" | "tier";
export type Point = [number, number];

// Dell's "up to 6 TB/s of reads per rack", in the trace's unit. A read claim.
export const DELL_READ_LINE_GBPS = 48_000;
export const DELL_READ_LINE_TB_PER_S = DELL_READ_LINE_GBPS / 8_000;

// How far a pipe reaches into the block at each end, as the flow hops do
// (backend/app/anatomy.py, _REACH), so the FlowLayer's markers ride inside.
const REACH = 2;
// Where along a data server's height its pipe leaves: below the block label.
const ROW = 0.7;

const BULK: Partial<Record<DataPhase, Direction>> = {
  stripe: "read",
  feed: "read",
  checkpoint: "write",
  tier: "tier",
  steady: "read",
};

/** Which way bulk data moves on this phase; null when none moves. */
export function flowDirection(phase: DataPhase): Direction | null {
  return BULK[phase] ?? null;
}

/** Stroke width in map units: linear, 12,000 Gb/s = 2.4, never under 0.3. */
export function pipeWidth(gbps: number): number {
  return Math.max(0.3, (gbps / 12_000) * 2.4);
}

export interface Pipe {
  /** The data server's region id, e.g. "data-ds1". */
  server: string;
  direction: Direction;
  /** This pipe's share: throughputGbps / dataServersStreaming. */
  widthGbps: number;
  width: number;
  /** From source to sink. */
  points: Point[];
  /** Where the share is written: inside the data server's block. */
  labelAt: Point;
}

function region(anatomy: PlatformAnatomy, id: string): PlatformRegion | undefined {
  return anatomy.regions.find((r) => r.id === id);
}

/** The data servers in map order, top to bottom. */
export function dataServers(anatomy: PlatformAnatomy): PlatformRegion[] {
  return anatomy.regions.filter((r) => r.kind === "dataserver").sort((a, b) => a.y - b.y);
}

/** One pipe per streaming data server; none when no bulk data moves. */
export function pipes(state: DataState | null, anatomy: PlatformAnatomy): Pipe[] {
  if (!state) return [];
  const direction = flowDirection(state.phase);
  const n = state.dataServersStreaming;
  if (!direction || n <= 0 || state.throughputGbps <= 0) return [];
  const clients = region(anatomy, "clients");
  const fanout = region(anatomy, "fanout");
  const object = region(anatomy, "protocol-object");
  const fabric = region(anatomy, "fabric");
  if (!clients || !fanout || !object || !fabric) return [];
  const widthGbps = state.throughputGbps / n;
  const width = pipeWidth(widthGbps);
  const servers = dataServers(anatomy).slice(0, n);
  // The gap between the fabric and the fan-out, where tiered data turns down.
  const gapLeft = fabric.x + fabric.w;
  const gapRight = fanout.x;
  return servers.map((server, i) => {
    const y = server.y + server.h * ROW;
    const yFan = Math.min(y, fanout.y + fanout.h - REACH);
    const atServer: Point = [server.x + REACH, y];
    const atFan: Point = [fanout.x + fanout.w - REACH, yFan];
    const atClients: Point = [clients.x + clients.w - REACH, yFan];
    let points: Point[];
    if (direction === "read") points = [atServer, atFan, atClients];
    else if (direction === "write") points = [atClients, atFan, atServer];
    else {
      // Down the gap and into the object engine. The top server takes the
      // leftmost lane and the highest entry, so no two pipes cross.
      const lane = gapLeft + ((gapRight - gapLeft) * (i + 1)) / (servers.length + 1);
      const entry = object.y + object.h * 0.42 + (object.h * 0.5 * (i + 0.5)) / servers.length;
      points = [atServer, atFan, [lane, yFan], [lane, entry], [object.x + object.w - 3 * REACH, entry]];
    }
    return {
      server: server.id,
      direction,
      widthGbps,
      width,
      points,
      labelAt: [server.x + server.w / 2, y + 0.5],
    };
  });
}

export interface QuestionToken {
  /** True on the layout step only: the token goes out and comes back, once. */
  travelling: boolean;
  /** True from the moment the client holds the layout. */
  badge: boolean;
  /** Clients to the metadata server; the answer returns along the same line. */
  path: Point[];
  /** Where the token rests and the badge sits: on the client block. */
  restAt: Point;
}

/** The one question: where it travels, and whether the answer is held. */
export function questionToken(
  state: DataState | null,
  anatomy: PlatformAnatomy,
): QuestionToken | null {
  const clients = region(anatomy, "clients");
  const fabric = region(anatomy, "fabric");
  const metadata = region(anatomy, "metadata");
  const first = dataServers(anatomy)[0];
  if (!state || !clients || !fabric || !metadata || !first) return null;
  // Between the first two pipes, clear of the client block's label.
  const y = first.y + first.h * ROW + 5.3;
  const restAt: Point = [clients.x + 3.2, y];
  // Up the gap between the clients and the fabric, then across the empty
  // band beside the metadata server and into its lower left corner: clear of
  // every block label. No pipe is drawn on the step that uses it.
  const gap = (clients.x + clients.w + fabric.x) / 2;
  const yMeta = metadata.y + metadata.h * 0.85;
  return {
    travelling: state.phase === "layout",
    badge: state.layoutHeld,
    path: [restAt, [gap, y], [gap, yMeta], [metadata.x + 3, yMeta]],
    restAt,
  };
}

/** "0 Gb/s of data" on the metadata server whenever bulk data moves. */
export function metadataTag(state: DataState | null): string | null {
  if (!state || !flowDirection(state.phase)) return null;
  return state.activeRegions.includes("metadata") ? null : "0 Gb/s of data";
}

export interface SumBarReading {
  gbps: number;
  direction: Direction | null;
  /** throughput / Dell's read line, capped at 1. */
  fraction: number;
  percent: number;
  /** True only for reads at or above the line: a write never "meets" it. */
  meetsReadLine: boolean;
}

export function sumBar(state: DataState | null): SumBarReading {
  const gbps = state?.throughputGbps ?? 0;
  const direction = state ? flowDirection(state.phase) : null;
  const fraction = Math.min(1, gbps / DELL_READ_LINE_GBPS);
  return {
    gbps,
    direction,
    fraction,
    percent: Math.round(fraction * 100),
    meetsReadLine: direction === "read" && gbps >= DELL_READ_LINE_GBPS,
  };
}

export interface FlowHop {
  id: string;
  label: string;
  points: Point[];
}

/**
 * The FlowLayer's hops for this direction. Reads are drawn as served. A
 * write runs the same hops backwards and says so. While data tiers, the two
 * hops that would cross the fabric to the clients follow that row's pipe
 * down to the object engine instead, so no marker runs towards the GPUs.
 * Every hop keeps its id: e2e/flowpath.check.mjs looks each one up.
 */
export function flowHopsFor<T extends FlowHop>(
  direction: Direction | null,
  hops: T[] | undefined,
  drawn: Pipe[] = [],
): T[] | undefined {
  if (!hops || direction === null || direction === "read") return hops;
  if (direction === "write") {
    return hops.map((h) => ({
      ...h,
      points: [...h.points].reverse(),
      label: h.label.replace("read direction drawn", "write direction drawn"),
    }));
  }
  return hops.map((h) => {
    const label = h.label.replace("read direction drawn", "tiering to object drawn");
    const [leg, row] = h.id.split("-");
    const pipe = drawn.find((p) => p.server === `data-${row}`);
    if (!pipe || pipe.points.length < 5) return { ...h, label };
    if (leg === "fabric") return { ...h, label, points: pipe.points.slice(1, 4) };
    if (leg === "clients") return { ...h, label, points: pipe.points.slice(3, 5) };
    return { ...h, label };
  });
}

export function gbpsText(gbps: number): string {
  return `${Math.round(gbps).toLocaleString("en-US")} Gb/s`;
}

const WHERE: Record<Direction, string> = {
  read: "from the data servers to the GPU clients",
  write: "from the GPU clients to the data servers",
  tier: "from the data servers to the object engine",
};

/** The overlay in a sentence, for a reader who cannot see it. */
export function describeStripes(state: DataState | null, anatomy: PlatformAnatomy): string {
  if (!state) return "";
  const drawn = pipes(state, anatomy);
  const parts: string[] = [];
  if (state.phase === "layout") {
    parts.push(
      "The client asks the metadata server one question, where the stripes live, and gets one answer.",
    );
  }
  if (drawn.length > 0) {
    parts.push(
      `${drawn.length} pipes, each ${gbpsText(drawn[0].widthGbps)}, run ${WHERE[drawn[0].direction]}. ` +
        "Each drawn server stands for an equal share of the rack's data servers.",
    );
    if (metadataTag(state)) parts.push("The metadata server carries 0 Gb/s of data.");
  }
  if (state.layoutHeld) parts.push("The client holds the layout and does not ask again.");
  return parts.join(" ");
}
