import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the Quantum-X800 visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "spine"
  | "leaf"
  | "endpoint"
  | "manager"
  | "optics"
  | "cooling";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface FabricRegion {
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

export interface FabricAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: FabricRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where traffic travels on the map (backend twinkit.flow).
  flowPaths?: FlowPathData[];
  // Estimated cable length between tiers (backend models.LinkClass).
  linkClasses?: LinkClass[];
}

export interface LinkClass {
  a: RegionKind;
  b: RegionKind;
  label: string;
  lengthM: number;
  basis: string;
}

export interface CreditLoopRow {
  lengthM: number;
  roundTripNs: number;
  processingPercent: number;
  inFlightKib: number;
  heldShare: number;
  ceilingPercent: number;
}

export interface CreditLoopResponse {
  constants: {
    label: string;
    value: number;
    unit: string;
    basis: "sourced" | "physics" | "estimate";
  }[];
  rows: CreditLoopRow[];
  note: string;
}

// When SHARP pays (backend app/collective.py, DCI-358).
export interface CollectiveCost {
  p: number;
  bytes: number;
  ringUs: number;
  rhdUs: number | null;
  sharpUs: number;
  host: "ring" | "rhd";
  chosen: "ring" | "rhd" | "sharp";
  ringOverSharp: number;
  rhdOverSharp: number | null;
  speedup: number;
  hostGbps: number;
  sharpGbps: number;
  overSatMax: boolean;
}

export interface CollectiveLimit {
  p: number;
  hops: number;
  treeDepth: number;
  limitRatio: number;
  ringHalfBytes: number;
  rhdHalfBytes: number | null;
  sharpHalfBytes: number;
}

export interface SharpJob {
  id: string;
  endpoints: number;
  bucketBytes: number;
  perStep: number;
  footprint: string[];
  savingMsPerStep: number;
  savingPerSlotMs: number;
}

export interface SharpAllocation {
  id: string;
  title: string;
  capacity: Record<string, number>;
  jobs: SharpJob[];
  chosen: string[];
  savedMsPerStep: number;
  greedyChosen: string[];
  greedySavedMs: number;
  ratioChosen: string[];
  ratioSavedMs: number;
  gainPercent: number;
  summary: string;
}

export interface CollectiveResponse {
  constants: {
    label: string;
    value: number;
    unit: string;
    basis: "sourced" | "assumption" | "estimate";
    note: string;
  }[];
  unit: string;
  table: CollectiveCost[];
  sweeps: { p: number; rows: CollectiveCost[] }[];
  limits: CollectiveLimit[];
  trace: {
    hostGbps: number;
    sharpGbps: number;
    ratio: number;
    fits: { p: number; against: "ring" | "rhd"; bytes: number; ports: number }[];
    endpoints: number;
    bucketBytes: number;
    rails: number;
    modelHostGbps: number;
    modelSharpGbps: number;
    unit: string;
  };
  allocations: SharpAllocation[];
  capacityNote: string;
  note: string;
}

export type FabricPhase =
  | "off"
  | "power"
  | "discover"
  | "routes"
  | "credits"
  | "ready"
  | "collective"
  | "sharp"
  | "burst"
  | "steady"
  // The manager-lost scenarios (backend models.ScenarioPhase).
  | "sm-lost"
  | "link-down"
  | "local-repair"
  | "port-waiting"
  | "takeover"
  | "sweep"
  | "repaired"
  | "stalled";

// One drawn link's entry in the credit ledger (backend models.LinkState).
// Illustrative values: the legend under the map says so.
export interface LinkState {
  a: string; // region id, upstream end (spine or leaf): the sender
  b: string; // region id, downstream end (leaf or endpoint): the receiver
  loadPercent: number; // 0..100
  creditFill: number; // 0..1, free receive buffer at b, as credits
  waiting: boolean; // the sender at a holds data and has no credit
}

export interface FabricState {
  step: number;
  phase: FabricPhase;
  label: string;
  description: string;
  activeRegions: string[];
  fabricTbps: number;
  peakLinkPercent: number;
  packetsSentWithoutCredit: number;
  stallMicrosPerSec: number;
  allreduceGbps: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Empty before the credits phase; absent on a response from an older backend.
  linkStates?: LinkState[];
  // Present on a failure scenario's steps only (backend models.ScenarioState).
  managerUp?: boolean;
  standbyUp?: boolean;
  deadLinks?: string[]; // "upstream>downstream" region ids
  flowsStranded?: number;
  flowsDetoured?: number;
  inactivePorts?: string[];
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  hasStandby: boolean;
}

export interface FabricResponse {
  trace: FabricState[];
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
