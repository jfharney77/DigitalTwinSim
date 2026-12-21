import type { Viz } from "@twinsim/twin-ui";
// Wire types for the R570 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "hpm"
  | "distribution"
  | "accelerator"
  | "network"
  | "boot"
  | "scm"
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

export type PackPhase = "fleet" | "pack" | "packed" | "fault" | "outcome";

export type OpenedBy = "first" | "cores" | "memory" | "accelerators" | "power" | "spare";

export interface Processor {
  id: string;
  name: string;
  coreType: "e-core" | "p-core";
  cores: number;
  threads: number;
  memoryCeilingGb: number;
  largestDimmGb: number;
}

export interface PowerSupply {
  id: string;
  name: string;
  supplies: number;
  redundant: boolean;
  ratedWatts: number;
  arrangement: string;
}

export interface Workload {
  name: string;
  kind: string;
  vcpus: number;
  memoryGb: number;
  accelerators: number;
  watts: number;
}

export interface WorkloadGroup {
  kind: string;
  label: string;
  count: number;
  vcpus: number;
  memoryGb: number;
  accelerators: number;
  watts: number;
}

export interface Fleet {
  id: string;
  name: string;
  summary: string;
  groups: WorkloadGroup[];
}

export interface Scenario {
  id: string;
  fleet: Fleet;
  processor: Processor;
  power: PowerSupply;
  overcommitPercent: number;
  baseWatts: number;
  acceleratorSlots: number;
  // Absent when they are the defaults.
  sparePolicy?: "none" | "n+1";
  hostReserveGb?: number;
}

export interface ServerState {
  index: number;
  openedBy: OpenedBy;
  workloads: number;
  usedCores: number;
  coreLimit: number;
  usedMemoryGb: number;
  memoryLimitGb: number;
  usedAccelerators: number;
  acceleratorLimit: number;
  usedWatts: number;
  wattLimit: number;
  psusFitted: number;
  psusLive: number;
  powered: boolean;
  closed: boolean;
}

export interface PackState {
  step: number;
  phase: PackPhase;
  label: string;
  description: string;
  activeRegions: string[];
  workload: Workload | null;
  targetServer: number | null;
  openedBy: OpenedBy | null;
  servers: ServerState[];
  serverCount: number;
  workloadsTotal: number;
  workloadsPlaced: number;
  workloadsUnplaceable: number;
  workloadsRemaining: number;
  // Two ledgers: used + stranded + open = bought.
  boughtCores: number;
  usedCores: number;
  strandedCores: number;
  openCores: number;
  boughtMemoryGb: number;
  usedMemoryGb: number;
  strandedMemoryGb: number;
  openMemoryGb: number;
  usedAccelerators: number;
  boughtAcceleratorSlots: number;
  fleetWatts: number;
  openedFirst: number;
  openedByCores: number;
  openedByMemory: number;
  openedByAccelerators: number;
  openedByPower: number;
  openedAsSpare?: number;
  // Servers over a limit. Exists to be zero.
  serversOverLimit: number;
  serversDark: number;
  workloadsOffline: number;
  cycleCost: number;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  fleetId: string;
  fleetName: string;
  processorId: string;
  processorName: string;
  powerId: string;
  powerName: string;
  sparePolicy?: "n+1";
}

export interface Outcome {
  scenarioId: string;
  processorId: string;
  processorName: string;
  cores: number;
  memoryCeilingGb: number;
  serverCount: number;
  binding: OpenedBy | null;
  strandedCores: number;
  strandedMemoryGb: number;
  workloadsUnplaceable: number;
  workloadsOffline: number;
  homelessOnWorstLoss: number;
  serversForNPlusOne: number;
  // The fleet's totals over one server's limits, rounded up, and the
  // resource that sets it. A lower bound; first fit can need more.
  volumeBound: number;
  volumeBoundBy: OpenedBy | null;
}

export interface ServerLoss {
  server: number;
  moved: { name: string; toServer: number }[];
  homeless: Workload[];
}

export interface PackResponse {
  trace: PackState[];
  viz?: Viz | null;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  scenario: Scenario | null;
  outcome: Outcome | null;
  comparison: Outcome[];
  losses: ServerLoss[];
  lossNote: string;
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
  scenarioId: string | null;
}

// GET /api/bounds (DCI-274): for every scenario, a number of servers no
// packing can go below, and how far first fit sits above it. The spare a
// scenario may keep is in neither count.
export interface BoundRow {
  scenarioId: string;
  packedServers: number;
  boundServers: number;
  boundKind: "volume" | "big-item" | "none";
  boundResource: OpenedBy | null;
  volumeServers: number;
  volumeResource: OpenedBy | null;
  bigItemServers: number;
  bigItemResource: OpenedBy | null;
  serversAboveBound: number;
  provedFewest: boolean;
  sentence: string;
}

export interface BoundsResponse {
  rows: BoundRow[];
  note: string;
}
