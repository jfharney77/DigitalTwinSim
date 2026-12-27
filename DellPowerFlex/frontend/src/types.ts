import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the PowerFlex pool visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "client"
  | "network"
  | "coordinator"
  | "node"
  | "protection"
  | "management";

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
  flowPaths?: FlowPathData[];
  photo: Photo | null;
}

export type ClusterPhase =
  | "off"
  | "cluster"
  | "pool"
  | "volumes"
  | "io"
  | "failure"
  | "rebuild"
  | "rebalanced"
  | "steady";

export interface ClusterState {
  step: number;
  phase: ClusterPhase;
  label: string;
  description: string;
  activeRegions: string[];
  nodesOnline: number;
  rebuildParticipants: number;
  iopsThousands: number;
  protectedPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
  // TI-132, second-node scenario only.
  fillPct?: number;
  spareNodesFree?: number;
}

export interface CapacityStep {
  step: number;
  data: number;
  copies: number;
  spare: number;
  free: number;
  lost: number;
  missing: number;
}

export interface Capacity {
  fillPct: number;
  poolNodes: number;
  usable: number;
  steps: CapacityStep[];
  thresholds: { nodes: number; percent: number }[];
  note: string;
}

export interface Scenario {
  id: string;
  title: string;
  kind: "happy" | "failure";
  summary: string;
  hero: string;
  phases: ClusterPhase[];
  sources: SourceLink[];
}

export interface ClusterResponse {
  trace: ClusterState[];
  viz?: Viz | null;
  capacity?: Capacity;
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

// DCI-114: one protection scheme at a node count. Below the scheme's minimum
// the row is not legal and `refusal` quotes Dell.
export interface ProtectionRow {
  scheme: string;
  label: string;
  nodes: number;
  legal: boolean;
  refusal: string;
  usablePercent: number;
  sparePercent: number;
  rebuildReadTb: number;
  rebuildMinutes: number;
  failuresToLoss: number;
  lossProbability: number;
}

export interface ProtectionResponse {
  nodes: number;
  nodeTb: number;
  rebuildGbS: number;
  nodeAfr: number;
  stripKib: number;
  rows: ProtectionRow[];
  note: string;
}
