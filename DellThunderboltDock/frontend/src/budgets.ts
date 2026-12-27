// The one cable's two budgets, read off a trace step for drawing (DCI-276).
// Pure: every number is the trace's own; nothing here re-derives a ledger.
import type { DockState, RegionKind } from "./types";

export const ADAPTER_RATING_W = 330;
// Dell's published maxima: 300 W to a Dell laptop plus 70.5 W of port budgets,
// before the dock's own draw. Nameplates that are not promised at once.
export const PUBLISHED_MAXIMA_W = 300 + 70.5;
export const LANES = 4;
export const LANE_GBPS = 40;

export interface WattEdge {
  from: RegionKind;
  to: RegionKind;
  watts: number;
}

export function wattEdges(s: DockState): WattEdge[] {
  return [
    { from: "adapter", to: "power", watts: s.adapterWatts },
    { from: "power", to: "pd", watts: s.hostWatts },
    { from: "cable", to: "pd", watts: s.hostWatts },
    { from: "host", to: "cable", watts: s.hostWatts },
    { from: "power", to: "downstream", watts: s.downstreamWatts },
  ];
}

// Square root, so 1 W is still visible beside 314.5 W.
export function strokeFor(watts: number, max = ADAPTER_RATING_W): number {
  return watts <= 0 ? 0 : 0.25 + 1.6 * Math.sqrt(watts / max);
}

export type StrandKind = "display" | "pcie" | "ethernet" | "usb" | "upstream";

export interface Strand {
  kind: StrandKind;
  gbps: number;
}

export interface LaneFill {
  down: Strand[];
  up: Strand[]; // one neutral strand: the trace has only the upstream total
  lanesDown: number; // 0 until the link trains, then 2, or 3 with Bandwidth Boost
  lanesUp: number;
}

export function laneFill(s: DockState): LaneFill {
  const linked = s.linkDownGbps > 0;
  const down: Strand[] = [
    { kind: "display", gbps: s.displayGbps },
    { kind: "pcie", gbps: s.pcieGbps },
    { kind: "ethernet", gbps: s.ethernetGbps },
    { kind: "usb", gbps: s.usbGbps },
  ];
  return {
    down: down.filter((x) => x.gbps > 0),
    up: s.upstreamGbps > 0 ? [{ kind: "upstream", gbps: s.upstreamGbps }] : [],
    lanesDown: linked ? (s.bandwidthBoost ? 3 : 2) : 0,
    lanesUp: linked ? (s.bandwidthBoost ? 1 : 2) : 0,
  };
}

export interface LanePiece {
  kind: StrandKind;
  lane: number;
  start: number; // Gb/s into the lane
  gbps: number;
}

// Pour the strands into lanes in order, cutting at each lane's 40 Gb/s.
export function pour(strands: Strand[], firstLane: number): LanePiece[] {
  const out: LanePiece[] = [];
  let at = 0;
  for (const { kind, gbps } of strands) {
    let left = gbps;
    while (left > 1e-9) {
      const lane = Math.floor(at / LANE_GBPS + 1e-9);
      const start = Math.max(0, at - lane * LANE_GBPS);
      const take = Math.min(left, LANE_GBPS - start);
      out.push({ kind, lane: firstLane + lane, start, gbps: take });
      at += take;
      left -= take;
    }
  }
  return out;
}
