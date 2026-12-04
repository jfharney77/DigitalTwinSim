import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Grace CPU Superchip visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "c2c"
  | "riser"
  | "network"
  | "management"
  | "power"
  | "feed"
  | "rack";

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
  // On the Grace CPU Superchip module itself; the outline is derived from these.
  onModule: boolean;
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

export type WattsPhase =
  | "empty"
  | "seat"
  | "standby"
  | "poweron"
  | "load"
  | "fill"
  | "budget"
  | "fault"
  | "swap"
  | "steady";

export interface WattsState {
  step: number;
  phase: WattsPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // The rack.
  budgetWatts: number;
  nodesRacked: number;
  nodesOnline: number;
  rackWatts: number;
  headroomWatts: number;
  nodesWithinBudget: number;
  coresWithinBudget: number;
  // The node in focus: cores + memory + rest === node, on every step.
  coresWatts: number;
  memoryWatts: number;
  restWatts: number;
  nodeWatts: number;
  memoryBandwidthGbps: number;
  memoryOnModuleGb: number;
  // The hero counters. Both exist to be zero, and both are computed.
  dimmSlots: number;
  memoryUpgradableGb: number;
  memoryReplacedGb: number;
  coresReplacedWithMemory: number;
  serviceMinutes: number;
  cfServiceMinutes: number;
  // The same node through the same model with its memory in DIMM slots.
  cfDimmSlots: number;
  cfMemoryWatts: number;
  cfNodeWatts: number;
  cfNodesOnline: number;
  cfRackWatts: number;
  cfNodesWithinBudget: number;
  cfCoresWithinBudget: number;
  cfMemoryUpgradableGb: number;
  cfMemoryReplacedGb: number;
  cfCoresReplacedWithMemory: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface WattsResponse {
  trace: WattsState[];
  viz?: Viz | null;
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
