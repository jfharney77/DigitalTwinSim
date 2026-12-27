// Pure helpers for the durability section (DCI-008). Tested in
// test/durability.test.ts with node --test.

import type { DurabilityQuery, NodeStyle } from "./types";

export const DURABILITY_DEFAULTS = {
  nodeStyle: "stand-alone" as NodeStyle,
  permanentSharePct: 10,
  returnHours: 24,
};

export interface PoolFields {
  nodes: number;
  drivesPerNode: number;
  driveTb: number;
  fillPct: number;
  nodeAfrPct: number;
  reprotectMbpsPerDrive: number;
}

/** The body to POST, or null when the default GET answers it. */
export function durabilityBody(
  pool: PoolFields,
  defaultPool: boolean,
  extra: { nodeStyle: NodeStyle; permanentSharePct: number; returnHours: number },
): DurabilityQuery | null {
  const unchanged =
    defaultPool &&
    extra.nodeStyle === DURABILITY_DEFAULTS.nodeStyle &&
    extra.permanentSharePct === DURABILITY_DEFAULTS.permanentSharePct &&
    extra.returnHours === DURABILITY_DEFAULTS.returnHours;
  if (unchanged) return null;
  return {
    nodes: pool.nodes,
    drivesPerNode: pool.drivesPerNode,
    driveTb: pool.driveTb,
    fillPct: pool.fillPct,
    nodeAfrPct: pool.nodeAfrPct,
    reprotectMbpsPerDrive: pool.reprotectMbpsPerDrive,
    ...extra,
  };
}

/** "one neighborhood of 6 nodes" / "2 neighborhoods: 20 and 20 nodes". */
export function neighborhoodWords(sizes: number[]): string {
  if (sizes.length === 1) return `one neighborhood of ${sizes[0]} nodes`;
  const list =
    sizes.length === 2
      ? `${sizes[0]} and ${sizes[1]}`
      : `${sizes.slice(0, -1).join(", ")} and ${sizes[sizes.length - 1]}`;
  return `${sizes.length} neighborhoods of ${list} nodes`;
}

/** Hours a year written for a reader: "under a minute", "about 20 minutes", "about 3 hours". */
export function hoursWords(h: number | null): string {
  if (h === null || !Number.isFinite(h)) return "–";
  const minutes = h * 60;
  if (minutes < 1) return "under a minute";
  if (minutes < 60) {
    const m = Math.max(1, Math.round(minutes));
    return `about ${m} minute${m === 1 ? "" : "s"}`;
  }
  const r = Math.round(h);
  return `about ${r} hour${r === 1 ? "" : "s"}`;
}

/** What one chassis failing costs a neighborhood, in words. */
export function chassisWords(together: number): string {
  if (together >= 4)
    return "All four nodes of each chassis share one neighborhood, so a whole chassis failing costs it four nodes at once.";
  if (together === 1)
    return "Each node of a chassis sits in a different neighborhood, so a whole chassis failing costs each neighborhood one node.";
  return `${together === 2 ? "Two" : together} of each chassis's four nodes share a neighborhood, so a whole chassis failing costs a neighborhood ${together} nodes at once.`;
}
