import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerScale F910 twin. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case to camelCase.

export type RegionKind =
  | "namespace"
  | "pool"
  | "node"
  | "policy"
  | "network"
  | "client"
  | "chassis"
  | "bay"
  | "cpu"
  | "memory"
  | "power"
  | "nic";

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

export interface TwinLink {
  directory: string;
  port: number;
  hash: string;
  label: string;
  why: string;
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
  related: TwinLink[];
}

export type ExpandPhase =
  | "running"
  | "rack"
  | "join"
  | "pool"
  | "policy"
  | "move"
  | "tiered"
  | "stranded";

export interface PoolState {
  id: string;
  model: string;
  compatibilityClass: string;
  nodeIds: string[];
  provisioned: boolean;
  drivesPerNode: number;
  driveTb: number;
  rawTb: number;
  usableTb: number;
  usedTb: number;
  usedPercent: number;
  stripeDataUnits: number;
  stripeParityUnits: number;
  nextNodeUsableTb: number | null;
}

export interface NodeCountRow {
  nodes: number;
  rawTb: number;
  usableTb: number;
  rawPerUsable: number;
}

export interface Placement {
  path: string;
  poolId: string;
  tb: number;
}

export interface PolicyMove {
  policy: string;
  path: string;
  sourcePool: string;
  targetPool: string;
  selectedTb: number;
  movedTb: number;
}

export interface ExpandState {
  step: number;
  phase: ExpandPhase;
  label: string;
  description: string;
  activeRegions: string[];
  elapsedSeconds: number;
  cycleCost: number;
  clusterNodes: number;
  provisionedNodes: number;
  unprovisionedNodes: number;
  unprovisioned: string[];
  pools: number;
  namespaces: number;
  pathsChanged: number;
  rawTb: number;
  usableTb: number;
  usedTb: number;
  usedF600Tb: number;
  usedF910Tb: number;
  usedPercent: number;
  moving: boolean;
  nodePools: PoolState[];
  paths: string[];
  placements: Placement[];
  moves: PolicyMove[];
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  isDefault: boolean;
}

export interface ExpandResponse {
  scenario: ScenarioInfo;
  trace: ExpandState[];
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
  nodeTable: NodeCountRow[];
  nodeTableNote: string;
}

// --- the heal line (/api/heal) -------------------------------------------

export interface HealTableRow {
  nodes: number;
  healSharePercent: number;
  cappedSharePercent: number;
  survivors: number;
  survivorsBelowPoolMinimum: boolean;
}

export interface PoolHeal {
  poolId: string;
  model: string;
  nodes: number;
  provisioned: boolean;
  rawTb: number;
  usableTb: number;
  usedTb: number;
  rawAfterTb: number;
  healLineTb: number;
  healLinePercent: number;
  healMarginTb: number;
  canHeal: boolean | null;
  survivors: number;
  survivorsBelowPoolMinimum: boolean;
  vhsReserveTb: number;
  writesDeniedAboveTb: number;
  dellFreeBandLowTb: number | null;
  dellFreeBandHighTb: number | null;
}

export interface HealStep {
  step: number;
  phase: ExpandPhase;
  pools: PoolHeal[];
  worstPoolId: string;
  worstMarginTb: number;
  allCanHeal: boolean;
  reading: string;
}

export interface HealSource {
  label: string;
  url: string;
  quote: string;
  settles: string;
}

export interface HealResponse {
  scenarioId: string;
  title: string;
  protection: string;
  explanation: string;
  derivation: string;
  table: HealTableRow[];
  steps: HealStep[];
  sources: HealSource[];
}

// --- the move planner (/api/move-plan) -----------------------------------

export type Provenance = "sourced" | "twin's" | "assumption";

export interface MoveConstant {
  id: string;
  label: string;
  value: number;
  unit: string;
  provenance: Provenance;
  note: string;
}

export interface MoveLevel {
  id: string;
  phi: number;
  rateGbps: number;
  tbPerHour: number;
  hoursForMove: number;
  provenance: Provenance;
  note: string;
}

export interface LoadBand {
  id: string;
  label: string;
  hours: string;
  clientLoad: number;
  phiMax: number;
  bestLevel: string;
  p99Ms: number;
  p99HighMs: number | null;
}

export interface MoveHour {
  index: number;
  hour: number;
  clientLoad: number;
  level: string;
  phi: number;
  tbThisHour: number;
  tbSoFar: number;
  p99Ms: number | null;
  overTarget: boolean;
  idleReason: string;
}

export interface MovePlan {
  id: string;
  title: string;
  rule: string;
  hours: MoveHour[];
  finished: boolean;
  totalH: number | null;
  finishesAt: string | null;
  finishDay: number | null;
  nights: number | null;
  breaksTarget: boolean;
  saturated: boolean;
  worstP99Ms: number | null;
  pausedHours: number;
  movedTb: number;
}

export interface TailBracket {
  cv2: number;
  idleP99Ms: number;
  attainable: boolean;
  loadLimit: number;
  nightPhiMax: number;
  nightLevel: string;
  nightsForMove: number | null;
}

export interface MovePlanResponse {
  startHour: number;
  targetP99Ms: number;
  moveTb: number;
  rMaxGbps: number;
  boundBy: string;
  writeAmplification: number;
  constants: MoveConstant[];
  levels: MoveLevel[];
  profile: number[];
  bands: LoadBand[];
  plans: MovePlan[];
  brackets: TailBracket[];
  reading: string;
  caveat: string;
  sources: HealSource[];
}
