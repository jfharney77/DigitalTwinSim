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
