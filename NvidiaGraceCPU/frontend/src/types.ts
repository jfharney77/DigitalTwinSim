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
  | "rack"
  // Where the same node's DIMM slots would be: dashed, never lit.
  | "ghost";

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
  | "steady"
  // the memory-fault-on-module failure scenario
  | "serving"
  | "absorbed"
  | "drained"
  | "restored";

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
  // The fault and swap are a what-if against NVIDIA's datasheet (DCI-020).
  premiseTitle?: string;
  premise?: string;
  heroCaption?: string;
  premiseSource?: { label: string; url: string } | null;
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

// One trace this twin can play: the happy path or its failure scenario.
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  holds: string;
  basis: string;
  sources: SourceLink[];
}

// GET /api/counterfactual: the other machine as a map, for the side-by-side
// view. Same regions in the same places, roles swapped.
export interface Counterfactual {
  baseTitle: string;
  title: string;
  note: string;
  moduleCaption: string;
  anatomy: NodeAnatomy;
  litWith: Record<string, string[]>;
}

// GET /api/capplan (DCI-198): cap or count under the rack's fixed budget.
export type Overlap = "roofline" | "additive";

export interface CapRow {
  nodes: number;
  fGhz: number;
  coresWatts: number;
  memoryWatts: number;
  restWatts: number;
  nodeWatts: number;
  rackWatts: number;
  throughput: number;
  costPerUnit: number;
}

export interface CapPlan {
  overlap: Overlap;
  overlapName: string;
  m: number;
  budgetWatts: number;
  slots: number;
  nodeCost: number;
  energyPrice: number;
  pue: number;
  intro: string;
  overlapNote: string;
  verdict: string;
  otherModel: string;
  sameReading: string;
  howToCap: string;
  uncapped: CapRow;
  filled: CapRow;
  rows: CapRow[];
  throughputGainPct: number;
  costChangePct: number;
  breakEvenKind: "always" | "never" | "below" | "above";
  breakEvenNodeCost: number | null;
  cheapestNodes: number;
  energyOptimalGhz: number;
  lowClock: {
    nodes: number;
    fGhz: number;
    rackWatts: number;
    throughputLossPct: number;
    savingPerYear: number;
  };
  estimates: string[];
}

// GET /api/capacity (TI-126): usable rack cores against GB per core.
export interface CapacityOption {
  gb: number;
  bandwidthGbps: number;
  nodes: number;
  coresAtMost: number;
  fullUpTo: number;
  crossoverGbPerCore: number | null;
}

export interface Capacity {
  budgetWatts: number;
  coresPerNode: number;
  defaultGb: number;
  graceNodeWatts: number;
  title: string;
  intro: string;
  verdict: string;
  roundingNote: string;
  bandwidthNote: string;
  options: CapacityOption[];
  dimm: {
    gb: number;
    wattsPerAddedGb: number;
    nodeWatts: number;
    nodes: number;
    coresAtMost: number;
    fullUpTo: number;
  };
  rows: { gbPerCore: number; grace: number[]; dimm: number }[];
  estimates: string[];
}
