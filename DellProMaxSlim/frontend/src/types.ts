import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Max Slim visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "wall"
  | "supply"
  | "rail"
  | "cpu"
  | "gpu"
  | "slot"
  | "memory"
  | "storage"
  | "board"
  | "cooling"
  | "chassis";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface TowerRegion {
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

export interface TowerAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: TowerRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where coolant or air travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
}

export type BudgetPhase =
  | "off"
  | "power"
  | "post"
  | "boot"
  | "idle"
  | "prepare"
  | "ramp"
  | "peak"
  | "sustained"
  | "done";

export type CpuBinding = "none" | "turbo" | "rail" | "total" | "cooler" | "base";

export interface BudgetState {
  step: number;
  phase: BudgetPhase;
  label: string;
  description: string;
  activeRegions: string[];
  cpuWatts: number;
  gpuWatts: number;
  restWatts: number;
  dcWatts: number;
  psuRatingWatts: number;
  headroomWatts: number;
  overBudgetWatts: number;
  loadPercent: number;
  efficiencyPercent: number;
  wallWatts: number;
  lossWatts: number;
  cpuBinding: CpuBinding;
  primaryRailAmps: number;
  secondRailAmps: number;
  slotHeadroomWatts: number;
  unsupportedConfigurations: number;
  elapsedSeconds: number;
  cycleCost: number;
}

// One processor, cooler and card (backend/app/engine.py).
export interface BuildRow {
  cpuId: string;
  cpuName: string;
  baseWatts: number;
  turboWatts: number | null;
  coolerWatts: number;
  gpuId: string;
  gpuName: string;
  gpuWatts: number;
  peakDcWatts: number | null;
  sustainedCpuWatts: number;
  fitsSlot: boolean;
  openReasons: string[];
  fitted: boolean;
}

export interface BuildSummary {
  offered: number;
  unsupported: number;
  open: number;
}

export interface BudgetResponse {
  trace: BudgetState[];
  viz?: Viz | null;
  cooler: CoolerSetting;
  rail: RailSetting;
  matrix: BuildRow[];
  summary: BuildSummary;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Present only when a supply other than the 360 W unit is selected.
  supplyUnit?: SupplyUnit;
}

export interface SupplyUnit {
  id: string;
  name: string;
  ratingWatts: number;
  rails: Record<string, number>;
  note: string;
  allowance: { restWatts: number; cpuWatts: number; cpuBinding: CpuBinding; assumed: boolean }[];
  cards: { gpuId: string; gpuName: string; gpuWatts: number; cpuWatts: number }[];
  regions: { id: string; label: string; description: string }[];
}

export type CoolerSetting = "125" | "65";
export type RailSetting = "one-rail" | "two-rail";
export type SupplySetting = "360" | "260";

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
