import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Private Cloud visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "controlplane"
  | "workload"
  | "hypervisor"
  | "compute"
  | "storage"
  | "network"
  | "fabric";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface CloudRegion {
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

export interface CloudAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: CloudRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type CloudPhase =
  | "off"
  | "pools"
  | "control"
  | "install"
  | "deploy"
  | "run"
  | "growstorage"
  | "switch"
  | "mixed";

export interface CloudState {
  step: number;
  phase: CloudPhase;
  label: string;
  description: string;
  activeRegions: string[];
  computeUnits: number;
  storageTb: number;
  hypervisorsActive: number;
  workloads: number;
  controlPlanes: number;
  workloadDowntimeSeconds: number;
  elapsedMinutes: number;
  cycleCost: number;
}

export interface CloudResponse {
  trace: CloudState[];
  // Optional drawing declarations (backend/app/viz.py).
  viz?: Viz | null;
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

// The wave planner for the hypervisor switch (backend/app/waves.py).
export interface WaveInputs {
  utilisation: number;
  ceiling: number;
  shareMoving: number;
  daysPerWave: number;
}

export interface Wave {
  wave: number;
  bought: number;
  reinstalled: number;
  oldHosts: number;
  newHosts: number;
  drainUtilisation: number | null;
  endDay: number;
}

export interface WaveResponse {
  inputs: WaveInputs;
  hosts: number;
  freeHosts: number;
  targetHosts: number;
  canStart: boolean;
  hostsToBuy: number;
  waves: Wave[];
  totalDays: number;
  extraCopyTb: number;
  poolTb: number;
  poolFreeTb: number;
  verdict: string;
  explanation: string;
  assumptions: { label: string; value: string; basis: "twin" | "estimate" | "dell" }[];
  notes: string[];
}

// The host strip drawn inside the compute pool: one cell per server.
export interface HostStrip {
  old: number; // still on VMware
  moved: number; // on Nutanix from earlier waves
  fresh: number; // joined Nutanix in the wave shown
}

// The five-year growth planner (backend/app/planner.py).
export interface PlanInputs {
  coresGrowth: number;
  tbGrowth: number;
  hciBayHeadroom: number;
}

export interface PlanYear {
  year: number;
  coresNeeded: number;
  tbNeeded: number;
  hciNodes: number;
  hciCores: number;
  hciTb: number;
  hciIdleCores: number;
  hciIdleTb: number;
  hciBaysFull: boolean;
  poolsServers: number;
  poolsStorageUnits: number;
  poolsCores: number;
  poolsTb: number;
  poolsIdleCores: number;
  poolsIdleTb: number;
}

export interface PlanResponse {
  inputs: PlanInputs;
  tbPerNode: number;
  rows: PlanYear[];
  strandingYear: number | null;
  stranded: "cores" | "storage" | null;
  verdict: string;
  assumptions: { label: string; value: string; basis: "twin" | "estimate" }[];
  notes: string[];
}

// The cutover planner (DCI-329), from GET /api/cutover.
export interface CutoverSlot {
  vm: string;
  service: string;
  code: string;
  instances: number;
  wave: number;
  lane: number;
  startMin: number;
  endMin: number;
  minutes: number;
}

export interface CutoverWave {
  wave: number;
  vms: number;
  cutoverMinutes: number;
  makespanMin: number;
  lowerBoundMin: number;
  startMin: number;
  endMin: number;
  window: number;
}

export interface CutoverPlan {
  lanes: number;
  windowMin: number;
  method: string;
  waves: CutoverWave[];
  slots: CutoverSlot[];
  totalMin: number;
  windows: number;
  fitsOneWindow: boolean;
  everyWaveFitsAWindow: boolean;
}

export interface CutoverResponse {
  title: string;
  explanation: string;
  naiveText: string;
  scope: string;
  vms: number;
  services: number;
  pairs: number;
  triplets: number;
  singletons: number;
  plan: CutoverPlan;
  serviceDowntimeSeconds: number;
  plannedRestartSeconds: number;
  plannedRestarts: { service: string; vm: string; minutes: number; note: string }[];
  naive: {
    batch: number;
    batchSizes: number[];
    servicesWholePerBatch: number[];
    servicesWholeTotal: number;
    serviceDowntimeSeconds: number;
    servicesDark: number;
    worstService: string;
    worstMinutes: number;
  };
  assumptions: { label: string; value: string }[];
}
