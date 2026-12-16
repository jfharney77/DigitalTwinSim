import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the Alienware Area-51 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "filter"
  | "fan"
  | "radiator"
  | "cpu"
  | "memory"
  | "board"
  | "gpu"
  | "supply"
  | "vent";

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

export type AirflowPhase =
  | "off"
  | "spinup"
  | "boot"
  | "idle"
  | "load"
  | "ramp"
  | "peak"
  | "soak"
  | "cooldown"
  // The clogged-bottom-filter scenario.
  | "clean"
  | "quarter"
  | "half"
  | "compensate"
  | "cleaned";

export interface AirflowState {
  step: number;
  phase: AirflowPhase;
  label: string;
  description: string;
  activeRegions: string[];
  fanPercent: number;
  intakeFansRunning: number;
  exhaustFans: number;
  frontCfm: number;
  bottomCfm: number;
  topCfm: number;
  intakeCfm: number;
  rearVentCfm: number;
  slotVentCfm: number;
  exhaustCfm: number;
  unfilteredIntakeCfm: number;
  pressurePa: number;
  cpuWatts: number;
  gpuWatts: number;
  restWatts: number;
  heatWatts: number;
  exhaustRiseC: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Only in the clogged-filter scenario: filter region id -> percent of its
  // bank's flow lost (an estimate).
  filterLostPercent?: Record<string, number>;
}

export interface Scenario {
  id: string;
  name: string;
  summary: string;
}

// One thing an owner could look at, clean / half clogged / fans sped up.
export interface SymptomRow {
  id: string;
  label: string;
  unit: string;
  clean: number;
  clogged: number;
  recovered: number;
  note: string;
}

// The full-speed balance for another fan layout (backend/app/engine.py).
export interface LayoutRow {
  id: string;
  name: string;
  note: string;
  intakeFans: number;
  exhaustFans: number;
  fanInCfm: number;
  fanOutCfm: number;
  passiveOutCfm: number;
  unfilteredInCfm: number;
  pressurePa: number;
  positive: boolean;
  built: boolean;
}

export interface AirflowResponse {
  trace: AirflowState[];
  viz?: Viz | null;
  layouts: LayoutRow[];
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  symptoms?: SymptomRow[];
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
