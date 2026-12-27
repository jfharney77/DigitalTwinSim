import { describe, expect, it } from "vitest";
import { jobActive, jobSize, withoutJob } from "./job";
import type { FabricConfig, Workload } from "./types";

const config = { product: "sn6000", leaves: 4, endpointsPerLeaf: 16 } as FabricConfig;
const w: Workload = { demandGbps: 8000, pattern: "alltoall", collectivePct: 0, jobEndpoints: 100, placement: "spread" };

describe("job placement", () => {
  it("applies to all-to-all on a leaf/spine fabric only", () => {
    expect(jobActive(config, w)).toBe(true);
    expect(jobActive(config, { ...w, pattern: "uniform" })).toBe(false);
    expect(jobActive({ ...config, product: "e3200" }, w)).toBe(false);
    expect(jobActive(config, withoutJob(w))).toBe(false);
  });
  it("is clamped to the fabric", () => {
    expect(jobSize(config, w)).toBe(64);
  });
  it("drops both fields", () => {
    expect(Object.keys(withoutJob(w))).toEqual(["demandGbps", "pattern", "collectivePct"]);
  });
});
