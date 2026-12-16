import type { Viz } from "@twinsim/twin-ui";
// Wire types for the R9825 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "legacy"
  | "network"
  | "footprint"
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "pcie"
  | "management"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface NodeRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  photo: Photo | null;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface NodeAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: NodeRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type ConsolidatePhase =
  | "legacy"
  | "rack"
  | "power"
  | "post"
  | "join"
  | "pilot"
  | "migrate"
  | "soak"
  | "retire"
  | "reclaim"
  | "consolidated";

export interface ConsolidateState {
  step: number;
  phase: ConsolidatePhase;
  label: string;
  description: string;
  activeRegions: string[];
  // The workload ledger: onOld + onNew + stranded = total on every step.
  workloadsTotal: number;
  workloadsOnOld: number;
  workloadsOnNew: number;
  // The same plan server by server (13 entries, old server 1 first).
  oldPerServer: number[];
  oldPoweredPerServer: boolean[];
  // Workloads on a powered-off server, or unaccounted for. Exists to be zero.
  workloadsStranded: number;
  plannedRestarts: number;
  oldServersPowered: number;
  // Old servers both drained and off.
  oldServersRetired: number;
  coresOnlineNew: number;
  coresCommittedNew: number;
  // The power ledger: old + new = total (illustrative watts).
  oldWatts: number;
  newWatts: number;
  totalWatts: number;
  rackUnitsOccupied: number;
  elapsedHours: number;
  cycleCost: number;
}

export interface Arithmetic {
  oldServers: number;
  oldCoresEach: number;
  oldRackUnitsEach: number;
  oldCoresTotal: number;
  oldRackUnitsTotal: number;
  newCores: number;
  newRackUnits: number;
  coreHeadroom: number;
  rackUnitsFreed: number;
  fitByCoresThisBuild: number;
  fitByCoresDenseBuild: number;
  denseBuildCoresEach: number;
}

export interface ConsolidateResponse {
  trace: ConsolidateState[];
  viz?: Viz | null;
  arithmetic: Arithmetic | null;
  // Leveled landing prose (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
}

export interface CatalogOption {
  id: string;
  name: string;
  summary: string;
  details: string;
}

export interface CatalogCategory {
  id: string;
  name: string;
  blurb: string;
  limits: string;
  regionIds: string[];
  options: CatalogOption[];
}

export interface UseCaseItem {
  categoryId: string;
  optionId: string;
  qty: number;
  rationale: string;
}

export interface UseCase {
  id: string;
  title: string;
  summary: string;
  narrative: string[];
  config: UseCaseItem[];
  outcomes: Stat[];
}

// How long to keep the old row powered (backend/app/fallback.py).
export interface HoldInputs {
  idleKw: number;
  pricePerKwh: number;
  pue: number;
  rollbackCost: number;
  pNeed: number;
  thetaH: number;
  coldRollbackCost: number;
  spacePerH: number;
}

export interface FallbackResponse {
  inputs: HoldInputs;
  hourlyCost: number;
  bestHoldH: number;
  bestCost: number;
  traceHoldH: number;
  costAtTrace: number;
  costRetireNow: number;
  heavyTailHoldH: number;
  heavyTailCost: number;
  tailShape: number;
  tailScaleH: number;
  coldHotH: number;
  coldRackedH: number;
  coldCost: number;
  curve: { hours: number; cost: number; heavyTailCost: number }[];
  title: string;
  intro: string;
  provenance: string;
  coldNote: string;
  tailNote: string;
}

// A fault after the old row is gone (backend/app/scenarios.py).
export type FaultPhase = "running" | "fault" | "restart" | "degraded" | "repaired";

export interface FaultState extends Omit<ConsolidateState, "phase"> {
  phase: FaultPhase;
  workloadsDown: number;
  unplannedRestarts: number;
  // Per R9825, the drawn (opened-up) one first.
  serverUp: boolean[];
  serverWorkloads: number[];
  memoryNeededGb: number;
  // Both 0 when there is only one R9825.
  memoryOnSurvivorGb: number;
  memoryUsedOnSurvivorGb: number;
  limitedBy: "" | "no server" | "memory";
}

export type MapState = ConsolidateState | FaultState;

export interface FaultResponse {
  trace: FaultState[];
  scenario: string;
  viz?: Viz | null;
  servers: number;
  dimmGb: number;
  memoryPerWorkloadGb: number;
  introTitle: string;
  intro: string;
}

export interface Scenario {
  id: string;
  name: string;
  summary: string;
}
