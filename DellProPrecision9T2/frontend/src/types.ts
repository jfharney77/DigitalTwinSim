import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Precision 9 T2 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "wall"
  | "supply"
  | "rail"
  | "cpu"
  | "gpu"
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
  | "idle"
  | "render"
  | "ask"
  | "second-600"
  | "dual-max-q"
  | "pair-idle"
  | "pair-render"
  | "done";

// One step of the trace. Two ledgers against one rating: what the machine
// draws, and what the build being weighed sums to at its listed watts.
export interface BudgetState {
  step: number;
  phase: BudgetPhase;
  label: string;
  description: string;
  activeRegions: string[];
  cpuWatts: number;
  cardAWatts: number;
  cardBWatts: number;
  gpuWatts: number;
  restWatts: number;
  dcWatts: number;
  psuRatingWatts: number;
  headroomWatts: number;
  overBudgetWatts: number;
  loadPercent: number;
  // The wire capitalises the letter after a digit (tests/test_engine.py).
  cards600W: number;
  cards300W: number;
  paperLabel: string;
  paperCards600W: number;
  paperCards300W: number;
  paperCpuWatts: number;
  paperGpuWatts: number;
  paperRestWatts: number;
  paperDcWatts: number;
  paperLoadPercent: number;
  paperHeadroomWatts: number;
  paperOverWatts: number;
  paperListed: boolean;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface MenuRow {
  id: string;
  name: string;
  cardCount: number;
  cardWatts: number;
  totalWatts: number;
  smallestSupplyWatts: number | null;
  loadPercent: number | null;
  totalLowWatts: number;
  smallestSupplyLowWatts: number | null;
  listed: boolean;
}

export interface WhyRow {
  id: string;
  label: string;
  cpuName: string;
  cpuWatts: number;
  cardsLabel: string;
  cardCount: number;
  gpuWatts: number;
  restWatts: number;
  totalWatts: number;
  supplyWatts: number;
  loadPercent: number;
  fits: boolean;
  headroomWatts: number;
  overWatts: number;
  smallerSupplyWatts: number | null;
  smallerLoadPercent: number | null;
  listed: boolean;
  fitted: boolean;
}

export interface ProcessorRow {
  cpuId: string;
  cpuName: string;
  cpuWatts: number;
  cardsWatts: number;
  bareWatts: number;
  restRoomWatts: number;
  totalWatts: number;
  marginWatts: number;
  fits: boolean;
}

export interface BudgetResponse {
  trace: BudgetState[];
  viz?: Viz | null;
  why: WhyRow[];
  menu: MenuRow[];
  secondCard: ProcessorRow[];
  restAllowanceWatts: number;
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
