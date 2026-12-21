import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the Dell Pro Tower visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "wall"
  | "supply"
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

export type BuildPhase = "pick" | "supply" | "refused" | "post" | "idle" | "office" | "full";

export type SourceTag = "dell" | "maker" | "estimate";

export interface BuildState {
  step: number;
  phase: BuildPhase;
  label: string;
  description: string;
  activeRegions: string[];
  cpuWatts: number;
  cardWatts: number;
  boardWatts: number;
  memoryWatts: number;
  driveWatts: number;
  restWatts: number;
  dcWatts: number;
  plannedDcWatts: number;
  psuRatingWatts: number;
  headroomWatts: number;
  overBudgetWatts: number;
  loadPercent: number;
  efficiencyPercent: number;
  wallWatts: number;
  supplyHeatWatts: number;
  // The same DC load on the supply that was not ordered; null when it could
  // not carry it.
  otherWallWatts: number | null;
  otherSupplyHeatWatts: number | null;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface LedgerPart {
  id: string;
  name: string;
  watts: number;
  source: SourceTag;
  note: string;
}

export interface Verdict {
  fits: boolean;
  reason: string;
  plannedDcWatts: number;
  psuRatingWatts: number;
  cardAllowanceWatts: number;
  shortByWatts: number;
}

// One card with the chosen processor, on both supplies (backend/app/engine.py).
export interface FitRow {
  cardId: CardId;
  cardName: string;
  cardWatts: number;
  source: SourceTag;
  listing: string;
  needsCable: boolean;
  plannedDcWatts: number;
  fitsSmall: boolean;
  fitsLarge: boolean;
  wallSmallWatts: number | null;
  heatSmallWatts: number | null;
  wallLargeWatts: number | null;
  heatLargeWatts: number | null;
  ordered: boolean;
}

export interface CurvePoint {
  dcWatts: number;
  smallEfficiencyPercent: number | null;
  largeEfficiencyPercent: number;
  smallHeatWatts: number | null;
  largeHeatWatts: number;
  smallEstimated: boolean;
  largeEstimated: boolean;
}

export interface RegionOverride {
  id: string;
  label: string;
  description: string;
  w: number | null;
}

export interface OrderEcho {
  cpu: CpuId;
  card: CardId;
  supply: SupplyId;
  cpuName: string;
  cardName: string;
  supplyName: string;
  otherSupplyName: string;
}

export interface BuildResponse {
  trace: BuildState[];
  viz?: Viz | null;
  order: OrderEcho;
  verdict: Verdict;
  parts: LedgerPart[];
  matrix: FitRow[];
  curve: CurvePoint[];
  regions: RegionOverride[];
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
}

export type CpuId = "i3-14100" | "i5-14500" | "i7-14700" | "ultra5-235" | "ultra7-265";
export type CardId = "integrated" | "rx-6300" | "rtx-a400" | "rx-7400" | "rtx-5060";
export type SupplyId = "180" | "360";

export interface Order {
  cpu: CpuId;
  card: CardId;
  supply: SupplyId;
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
