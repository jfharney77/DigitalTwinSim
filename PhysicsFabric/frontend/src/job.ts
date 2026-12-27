import type { FabricConfig, Workload } from "./types";

// TI-068: the engine's rule for when a job applies: all-to-all traffic on a
// leaf/spine fabric with a job size set.
export function jobActive(config: FabricConfig, w: Workload): boolean {
  return config.product !== "e3200" && w.pattern === "alltoall" && w.jobEndpoints != null;
}

export function jobSize(config: FabricConfig, w: Workload): number {
  return Math.min(w.jobEndpoints ?? 0, config.leaves * config.endpointsPerLeaf);
}

export function withoutJob(w: Workload): Workload {
  const { jobEndpoints: _size, placement: _where, ...rest } = w;
  return rest;
}
