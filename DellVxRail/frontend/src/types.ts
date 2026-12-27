import type { Viz } from "@twinsim/twin-ui";
// Wire types for the VxRail visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "compute"
  | "memory"
  | "storage"
  | "boot"
  | "network"
  | "management"
  | "power"
  | "fabric";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ClusterRegion {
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

export interface ClusterAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ClusterRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type BringUpPhase =
  | "off"
  | "power"
  | "esxi"
  | "discovery"
  | "primary"
  | "cluster"
  | "vsan"
  | "online";

// Day-2 phases of the node-add-mismatch scenario (backend/app/nodeadd.py).
export type NodeAddPhase =
  | "serving"
  | "racked"
  | "found"
  | "check"
  | "refused"
  | "reimage"
  | "recheck"
  | "join"
  | "rebalance"
  | "expanded";

// Day-2 phases of the maintenance scenarios (backend/app/maintenance.py).
export type MaintenancePhase =
  | "request"
  | "check"
  | "refuse"
  | "evacuate"
  | "service"
  | "relayout"
  | "return"
  | "rebalance"
  | "restored";

// Phases of the two-node scenarios (backend/app/twonode.py).
export type TwoNodePhase =
  | "healthy"
  | "witness-lost"
  | "node-lost"
  | "recount"
  | "witness-back"
  | "restart"
  | "node-back"
  | "restored";

export interface FirstRunState {
  step: number;
  phase: BringUpPhase | NodeAddPhase | MaintenancePhase | TwoNodePhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  progressPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Scenario-only fields: absent from the first-run trace (the backend
  // serializes with exclude_none), present on every node-add step.
  failedRegions?: string[];
  vsanNodes?: number;
  mismatchedNodesInVsan?: number;
  datastoreTb?: number;
  vmsRunning?: number;
  clusterVersion?: string;
  nodeVersion?: string;
  // Maintenance-scenario fields (DCI-129): absent everywhere else.
  raidLayout?: string;
  fillPct?: number;
  drainLinePct?: number;
  appliedLinePct?: number;
  fillAboveDrainLinePct?: number;
  nodeFillPct?: number[];
  usedTb?: number;
  evacuatedTb?: number;
  awayHours?: number;
  // Two-node-scenario fields (TI-072): absent everywhere else.
  votesReachable?: number;
  votesNeeded?: number;
  votesTotal?: number;
  dataCopiesHealthy?: number;
}

// GET /api/twonode: the eight up/down combinations, computed by the backend.
export interface TwoNodeRow {
  nodeA: boolean;
  nodeB: boolean;
  witness: boolean;
  votesReachable: number;
  votesNeeded: number;
  dataCopies: number;
  available: boolean;
}

// GET /api/drainline: the drain line by host count, computed by the backend.
export interface DrainRow {
  hosts: number;
  layout: string | null;
  shortPct: number | null;
  longPct: number | null;
}

export interface DrainTable {
  policy: string;
  relayoutHours: number;
  rows: DrainRow[];
}

export interface ScenarioInfo {
  id: string;
  title: string;
  kind: "happy" | "failure";
  summary: string;
  hero: string;
  phases: string[];
  sources: SourceLink[];
}

export interface FirstRunResponse {
  trace: FirstRunState[];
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

// --- Rolling upgrade (DCI-285) ---

export interface UpgradeRow {
  link: number;
  ram: number;
  usedGb: number;
  rho: number;
  evacuateS: number;
  perHostS: number;
  clusterS: number;
  rebootShare: number;
}

export interface UpgradeInput {
  id: string;
  label: string;
  value: number;
  unit: string;
  basis: string;
  note: string;
}

export interface UpgradeResponse {
  request: import("./upgrade").Choice;
  turn: import("./upgrade").Turn;
  cluster: import("./upgrade").Cluster;
  rows: UpgradeRow[];
  question: {
    prompt: string;
    choices: string[];
    answer: number;
    fromS: number;
    toS: number;
    savedS: number;
    savedShare: number;
    explanation: string;
  };
  inputs: UpgradeInput[];
  links: number[];
  rams: number[];
  dirtyRates: number[];
  reboots: number[];
  repairTimerS: number;
  intro: string;
  verdicts: { id: string; text: string }[];
  floorNote: string;
  precopyNote: string;
  basis: string;
  sources: { label: string; url: string }[];
}
