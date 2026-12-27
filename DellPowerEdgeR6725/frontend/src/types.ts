import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R6725 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "cpu"
  | "coldplate"
  | "coolant"
  | "dimm"
  | "cooling"
  | "storage"
  | "boot"
  | "network"
  | "management"
  | "riser"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ServerRegion {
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

export interface ServerAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ServerRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type CoolingPhase =
  | "pick-cpu"
  | "thermal-config"
  | "ambient-class"
  | "power-on"
  | "load"
  | "steady";

export type VerdictKind =
  | "air"
  | "air-restricted"
  | "dlc-required"
  | "not-supported"
  | "not-listed";

export interface VerdictCell {
  chassisId: string;
  ashrae: string;
  kind: VerdictKind;
  fan: string;
  maxInletC: number | null;
  conflict?: TableConflict;
}

// Table 37 and the chassis's air table disagreeing at A2; absent when they agree.
export interface TableConflict {
  matrixTable: string;
  matrixKind: VerdictKind;
  matrixMaxInletC: number | null;
  airTable: string;
  airKind: VerdictKind;
  airMaxInletC: number | null;
  note: string;
}

export interface Order {
  cpuModel: string;
  cpuCores: number;
  cpuTdpWatts: number;
  cpuGroup: string;
  chassisId: string;
  chassisLabel: string;
  driveBays: number;
  ashrae: string;
  classMaxInletC: number;
  verdict: VerdictCell;
  dlcRequired: boolean;
  refused: boolean;
  reason: string;
  conditions: string[];
  dimmSlots: number;
  dimmGb: number;
  memoryGb: number;
  psuWatts: number;
  psuMode: string;
  alternatives: VerdictCell[];
  conflict?: TableConflict;
}

export interface CoolingState {
  step: number;
  phase: CoolingPhase;
  label: string;
  description: string;
  activeRegions: string[];
  cpuWatts: number;
  memoryWatts: number;
  drivesWatts: number;
  otherWatts: number;
  systemWatts: number;
  heatToLiquidWatts: number;
  heatToAirWatts: number;
  cpuToLiquidWatts: number;
  cpuToAirWatts: number;
  coldPlates: number;
  airflowM3H: number;
  faceVelocityMs: number;
  faceVelocityTwoUMs: number;
  allAirVelocityMs: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface CoolingResponse {
  order: Order;
  trace: CoolingState[];
  viz?: Viz | null;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
}

// The order the page asks for: ids from GET /api/options.
export interface OrderRequest {
  cpu: string;
  chassis: string;
  ashrae: string;
}

export interface CpuOption {
  model: string;
  cores: number;
  tdpWatts: number;
  inMatrix: boolean;
}

export interface ChassisOption {
  id: string;
  label: string;
  driveBays: number;
}

export interface ClassOption {
  id: string;
  minC: number;
  maxC: number;
}

export interface Options {
  cpus: CpuOption[];
  chassis: ChassisOption[];
  classes: ClassOption[];
  defaultCpu: string;
  defaultChassis: string;
  defaultAshrae: string;
  storeHeatsinkLineWatts: number;
  storeHeatsinkLineSource: string;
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
  order: OrderRequest | null;
}

// GET/POST /api/nearest (backend/app/nearest.py): the nearest orders Dell's
// tables allow on air, ranked by what the buyer gives up.
export type ChangeKind = "cpu" | "chassis" | "class";

export interface Move {
  cpuModel: string;
  cpuCores: number;
  cpuTdpWatts: number;
  chassisId: string;
  chassisLabel: string;
  driveBays: number;
  ashrae: string;
  cell: VerdictCell;
  coresDelta: number;
  baysDelta: number;
  inletCapC: number;
  changes: ChangeKind[];
  driveTypeChanged: boolean;
  note: string;
}

export interface NearestResponse {
  cpu: string;
  chassis: string;
  ashrae: string;
  verdict: VerdictCell;
  classMaxInletC: number;
  keep: ChangeKind[];
  moves: Move[];
  fullClass: Move[];
  ranking: string;
  explainTitle: string;
  explain: string;
}
