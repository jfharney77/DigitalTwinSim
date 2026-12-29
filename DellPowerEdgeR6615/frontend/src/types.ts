import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R6615 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind = "storage" | "cooling" | "cpu" | "dimm" | "riser" | "power";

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

export type PopulatePhase =
  | "one-module"
  | "half-the-channels"
  | "twelve-small"
  | "twelve-default"
  | "twelve-dense"
  | "twelve-largest"
  | "cores-share"
  | "beside-the-successor"
  | "bought-full"
  | "no-slot-left"
  | "all-twelve-out"
  | "refilled"
  | "bought-half"
  | "runs-at-half"
  | "six-more";

export interface PopulateState {
  step: number;
  phase: PopulatePhase;
  label: string;
  description: string;
  activeRegions: string[];
  dimms: number;
  dimmGb: number; // 0 with nothing fitted
  spareSlots: number;
  capacityGb: number;
  busMts: number;
  ceilingGbs: number;
  sweepSeconds: number | null; // null with nothing fitted
  balanced: boolean;
  modulesRemoved: number;
  cpu: string;
  cores: number;
  perCoreGbs: number;
  cycleCost: number;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  basis: string;
}

export interface PopulateResponse {
  scenario: ScenarioInfo;
  trace: PopulateState[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
}

export interface BoardRequest {
  dimms: number;
  dimmGb: number;
  cpu: string;
}

export interface Growth {
  targetGb: number;
  possible: boolean;
  dimmGb: number;
  modulesBought: number;
  modulesRemoved: number;
  ceilingGbs: number;
  text: string;
}

export interface BoardVerdict {
  board: BoardRequest;
  capacityGb: number;
  spareSlots: number;
  busMts: number;
  ceilingGbs: number;
  sweepSeconds: number;
  balanced: boolean;
  balanceNote: string;
  moduleBasis: string;
  moduleNote: string;
  cores: number;
  cpuWatts: number;
  cpuListed: boolean;
  perCoreGbs: number;
  heatsinks: string[];
  thermalNote: string;
  growth: Growth;
}

export interface Option {
  id: string;
  label: string;
}

export interface Options {
  counts: number[];
  dimmGb: number[];
  cpus: Option[];
  default: BoardRequest;
}

export interface ThermalRequest {
  cpu: string;
  cage: string;
  dimmGb: number;
  gpu: boolean;
}

export interface ThermalVerdict {
  request: ThermalRequest;
  ctdpWatts: number;
  cageLabel: string;
  answer: "air" | "liquid" | "not-supported" | "not-listed";
  maxInletC: number | null;
  binding: string;
  reasons: { part: string; answer: string; maxInletC: number | null; table: string }[];
  text: string;
}

export interface ThermalRow {
  label: string;
  ids: string[];
  note: string;
  cells: string[];
}

export interface ThermalMatrix {
  intro: string;
  warmer: string;
  source: string;
  default: ThermalRequest;
  cages: { id: string; front: string; rear: string; label: string; gpu: boolean }[];
  cpus: ThermalRow[];
  modules: ThermalRow[];
}

export interface CurvePoint {
  dimms: number;
  dimmGb: number;
  capacityGb: number;
  mts: number;
  ceilingGbs: number;
  basis: string;
}

export interface CurveLine {
  id: string;
  machine: string;
  how: string;
  twinDirectory: string;
  twinPort: number;
  points: CurvePoint[];
}

export interface Contrast {
  lines: CurveLine[];
  note: string;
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
  build: BoardRequest | null;
}
