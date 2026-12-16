import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Max Tower T2 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "wall"
  | "supply"
  | "rail"
  | "cpu"
  | "gpu"
  | "slot"
  | "aux"
  | "memory"
  | "storage"
  | "board"
  | "cooling";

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
  elapsedSeconds: number;
  cycleCost: number;
}

// The peak-step arithmetic for another build (backend/app/engine.py).
export interface FitRow {
  psuId: string;
  psuName: string;
  psuRatingWatts: number;
  cpuId: string;
  cpuName: string;
  cpuPeakWatts: number;
  gpuId: string;
  gpuName: string;
  gpuPeakWatts: number;
  restWatts: number;
  peakDcWatts: number;
  headroomWatts: number;
  overBudgetWatts: number;
  fits: boolean;
  fitted: boolean;
}

// One point of the supply's efficiency curve; estimated below 20% load.
export interface EfficiencyPoint {
  loadPercent: number;
  efficiencyPercent: number;
  estimated: boolean;
}

export interface BudgetResponse {
  trace: BudgetState[];
  viz?: Viz | null;
  matrix: FitRow[];
  efficiencyCurve: EfficiencyPoint[];
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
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

// What spare supply headroom costs (GET /api/energy).
export interface CurvePoint {
  dcWatts: number;
  efficiencyPercent: number;
  efficiencyHighPercent: number;
  certified: boolean;
}

export interface EnergyRow {
  psuId: string;
  psuName: string;
  psuRatingWatts: number;
  fits: boolean;
  overBudgetWatts: number;
  reference: boolean;
  idleLoadPercent: number;
  idleWallWatts: number | null;
  loadWallWatts: number | null;
  annualKwh: number | null;
  idleDiffWatts: number | null;
  loadDiffWatts: number | null;
  annualDiffKwh: number | null;
  largestCard: { id: string; name: string; boardWatts: number } | null;
  curve: CurvePoint[];
}

export interface EnergyOption {
  id: string;
  name: string;
  watts: number;
}

export interface EnergyResponse {
  cpuId: string;
  gpuId: string;
  idleDcWatts: number;
  loadDcWatts: number;
  cpus: EnergyOption[];
  gpus: EnergyOption[];
  rows: EnergyRow[];
  idleGap: {
    smallPsuId: string;
    largePsuId: string;
    watts: number;
    lowWatts: number;
    highWatts: number;
  } | null;
  title: string;
  intro: string;
  notes: string;
}
