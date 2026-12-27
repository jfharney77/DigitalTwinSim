import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Max Micro visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "mains"
  | "adapter"
  | "peripheral"
  | "dcin"
  | "usb"
  | "cpu"
  | "gpu"
  | "memory"
  | "storage"
  | "cooling"
  | "regulator";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface BoardRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  zone?: "outside" | "chassis";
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

export interface TwinAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: BoardRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type LaptopAnatomy = TwinAnatomy;

export type ShiftPhase = "idle" | "viewport" | "burst" | "sustained" | "done";
export type LimitedBy = "demand" | "heat" | "adapter";

export interface ShiftState {
  step: number;
  phase: ShiftPhase;
  label: string;
  description: string;
  activeRegions: string[];
  scenario: string;
  shareRule: "cpu-first" | "gpu-first" | "proportional";
  adapterRatingWatts: number;
  cpuDemandWatts: number;
  gpuDemandWatts: number;
  memoryWatts: number;
  storageWatts: number;
  platformWatts: number;
  portsWatts: number;
  cpuWatts: number;
  gpuWatts: number;
  cpuHeatCutWatts: number;
  gpuHeatCutWatts: number;
  cpuGivenBackWatts: number;
  gpuGivenBackWatts: number;
  demandWatts: number;
  systemWatts: number;
  headroomWatts: number;
  overBudgetWatts: number;
  internalPowerSupplies: number;
  cpuInletC: number;
  cpuC: number;
  gpuC: number;
  cpuLimitedBy: LimitedBy;
  gpuLimitedBy: LimitedBy;
  cpuGivenBackWhTotal: number;
  elapsedSeconds: number;
  durationSeconds: number;
  cycleCost: number;
}

export interface ShiftResponse {
  trace: ShiftState[];
  viz?: Viz | null;
  scenario: string;
  adapterRatingWatts: number;
  volumeLitres: number;
  introTitle: string;
  intro: string;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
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

export interface TimeRange {
  lowSeconds: number;
  highSeconds: number;
}

export interface ValueRow {
  scenario: string;
  title: string;
  adapterWatts: number;
  portsWatts: number;
  jobSeconds: number;
  processorJob: TimeRange;
  cardJob: TimeRange;
}

export interface ValueResponse {
  estimated: boolean;
  baselineAdapterWatts: number;
  exponentLow: number;
  exponentHigh: number;
  rows: ValueRow[];
  note: string;
}
