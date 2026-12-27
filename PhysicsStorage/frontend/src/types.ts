// Wire types for the storage-platforms simulator (mirror of
// backend/app/models.py).

export type Product =
  | "powerstore" | "powermax" | "powerscale" | "objectscale"
  | "powerflex" | "exascale";
export type DriveClass = "nvme" | "ssd" | "hdd" | "qlc";
export type Protection = "raid5" | "raid6" | "mirror" | "ec8+2" | "ec16+4";
export type Srdf = "off" | "sync" | "async";

export interface StorageConfig {
  product: Product;
  units: number;
  drivesPerUnit: number;
  driveTb: number;
  driveClass: DriveClass;
  protection: Protection;
  nicGbps: number;
  srdf: Srdf;
  distanceKm: number;
  smallObjects: boolean;
  immutable: boolean;
  lightningUnits: number;
  fileUnits: number;
  objectUnits: number;
  blockUnits: number;
}

export interface Workload {
  iopsDemandK: number;
  blockKb: number;
  readPct: number;
  sequentialPct: number;
  workingSetFitPct: number;
  ingestTbDay: number;
  snapshotsPerDay: number;
  reductionRatio: number;
  /** Requests kept in flight (closed loop). Absent or 0: the demand dial sets the load. */
  outstanding?: number;
}

export type EventAction =
  | "set-workload"
  | "fail-drive"
  | "fail-controller"
  | "fail-node"
  | "add-nodes"
  | "attempt-delete"
  | "write-burst";

export interface SimEvent {
  atH: number;
  action: EventAction;
  value?: number | null;
  workload?: Workload | null;
}

// Turns the flash write-amplification model on. A null dial means "use the
// backend's constant"; the page never holds those numbers itself.
export interface FlashSettings {
  overprovisionPct: number | null;
  peCycles: number | null;
}

export interface Scenario {
  config: StorageConfig;
  workload: Workload;
  durationH: number;
  events: SimEvent[];
  flash: FlashSettings | null;
  /** How p99 is computed (DCI-070): "fixed" is 3 × the mean, "pk" reads it off the queue. */
  queueTail: "fixed" | "pk";
  /** Service-time variability c² for "pk", 0 to 1; null is the product's constant. */
  serviceScv: number | null;
}

export type RuleLevel = "ok" | "warning" | "error";

export interface Validation {
  ruleId: string;
  level: RuleLevel;
  message: string;
  source: string;
}

export interface SimState {
  tH: number;
  online: boolean;
  rawTb: number;
  usableTb: number;
  effectiveTb: number;
  usedTb: number;
  snapshotTb: number;
  usedPct: number;
  reductionRatio: number;
  capacityAlert: "none" | "80" | "90" | "95";
  iopsCapacityK: number;
  iopsDeliveredK: number;
  iopsDemandK: number;
  throughputGbs: number;
  latencyMs: number;
  p99Ms: number;
  utilizationPct: number;
  cacheHitPct: number;
  saturated: boolean;
  unitsOnline: number;
  rebuilding: boolean;
  rebuildPct: number;
  rebuildHoursLeft: number;
  exposure: boolean;
  lastRebuildH: number;
  srdfLatencyMs: number;
  rpoSeconds: number;
  poolUtilPct: Record<string, number>;
  gpuIdleDueToDataPct: number;
  regionLoad: Record<string, number>;
  flashModel: boolean;
  liveFraction: number;
  writeAmplification: number;
  writeCostFactor: number;
  ceilingFactor: number;
  hostTbDay: number;
  flashTbDay: number;
  wearPctPerYear: number;
  yearsToRatedWear: number | null;
  wearPct: number;
  serviceMs: number;
  queueFactor: number;
  rebuildFactor: number;
  addedMs: number;
  rhoClamp: number;
  /** Closed loop only: delivered × latency. */
  littlesN?: number;
  /** Closed loop only: utilization past rhoClamp, read off the unclamped curve. */
  pastClamp?: boolean;
}

export interface LogEntry {
  tH: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  peakLatencyMs: number;
  steadyLatencyMs: number;
  minDeliveredRatio: number;
  hoursSaturated: number;
  rebuildHours: number;
  finalUsedPct: number;
  dataSurvived: boolean;
  peakWriteAmplification: number;
  minCeilingFactor: number;
  finalWearPct: number;
}

export interface FlashCurvePoint {
  usedPct: number;
  liveFraction: number;
  writeAmplification: number;
  writeCostFactor: number;
}

// Everything the Flash panel draws that is not per-tick, from the backend.
export interface FlashReadout {
  enabled: boolean;
  flashPool: boolean;
  overprovisionPct: number;
  peCycles: number;
  defaultOverprovisionPct: number;
  defaultPeCycles: number;
  overprovisionPctRange: [number, number];
  peCyclesRange: [number, number];
  referenceUsedPct: number;
  waReference: number;
  alertUsedPct: number[];
  waLogThresholds: number[];
  curve: FlashCurvePoint[];
  estimated: string[];
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
  flash: FlashReadout | null;
}

export type RegionKind =
  | "controller" | "media" | "cache" | "node" | "network" | "namespace"
  | "replication" | "pool" | "client";

export interface MapRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface ProductMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: MapRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface ConfigPreset {
  id: string;
  name: string;
  blurb: string;
  config: StorageConfig;
}

export interface WorkloadPreset {
  id: string;
  name: string;
  workload: Workload;
}

export interface GuidedScenario {
  id: string;
  title: string;
  narration: string[];
  question: string;
  scenario: Scenario;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  inputs: string[];
  explanation: string;
}
