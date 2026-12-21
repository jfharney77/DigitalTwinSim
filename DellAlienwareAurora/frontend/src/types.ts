import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the Alienware Aurora visualizer. These mirror the pydantic
// models in backend/app/models.py and backend/app/supply.py, which serialize
// snake_case to camelCase.

export type RegionKind =
  | "vent"
  | "vrm"
  | "cpu"
  | "cooling"
  | "memory"
  | "board"
  | "gpu"
  | "storage"
  | "supply"
  | "wall";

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
  // Where power travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
}

export type BudgetPhase =
  | "off"
  | "standby"
  | "post"
  | "desktop"
  | "game-load"
  | "cpu-burst"
  | "both-limits"
  | "done";

export interface BudgetState {
  step: number;
  phase: BudgetPhase;
  label: string;
  description: string;
  activeRegions: string[];
  psuRatedWatts: number;
  cpuPackageWatts: number;
  vrmLossWatts: number;
  cpuRailWatts: number;
  gpuWatts: number;
  restWatts: number;
  dcLoadWatts: number;
  headroomWatts: number;
  overBudgetWatts: number;
  loadPercent: number;
  efficiencyPercent: number;
  wallWatts: number;
  supplyHeatWatts: number;
  buildsWithoutAListedSupply: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface BuildRow {
  id: string;
  name: string;
  processor: string;
  card: string;
  listedBuilds: number;
  cpuMaxWatts: number;
  cardWatts: number;
  nvidiaRequiredWatts: number;
  cpuRailWatts: number;
  restWatts: number;
  dcLoadWatts: number;
  listedSupplyWatts: number | null;
  percentOfSupply: number;
  headroomOnSupplyWatts: number;
  fitsSupply: boolean;
  nvidiaMarginWatts: number;
  note: string;
  built: boolean;
}

export interface CurvePoint {
  loadPercent: number;
  efficiencyPercent: number;
  certified: boolean;
}

export interface SensitivityCell {
  vrmEfficiencyPercent: number;
  restWatts: number;
  dcLoadWatts: number;
  headroomWatts: number;
}

export interface BudgetResponse {
  trace: BudgetState[];
  viz?: Viz | null;
  builds: BuildRow[];
  curve: CurvePoint[];
  sensitivity: SensitivityCell[];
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

// --- the supply read-out (backend/app/supply.py) ----------------------------

export interface FrontierPoint {
  filterMs: number;
  minOppPercent: number;
  tripsPerHour: number;
  pessimisticTripsPerHour: number;
  withinLimitTripsPerHour: number;
}

export interface SupplyLoadRow {
  loadId: string;
  dcW: number;
  loadPercent: number;
  wallW: number;
  heatW: number;
  efficiencyPercent: number;
  holdUpMs: number;
  catalogHoldUpMs: number;
  frontier: FrontierPoint[];
  lowerFrontier: FrontierPoint[];
  worstTripsPerHour: number;
  bestTripsPerHour: number;
  worstWithinLimitTripsPerHour: number;
  oppPercentForTarget: number;
  withinLimitOppPercentForTarget: number;
}

export interface MapCell {
  tripsPerHour: number;
  withinLimitTripsPerHour: number;
  passesExcursionTest: boolean;
  passesLowerTest: boolean;
}

export interface MarginMap {
  loadId: string;
  oppPercents: number[];
  filterMs: number[];
  rows: MapCell[][];
}

export interface EnvelopePoint {
  ms: number;
  percent: number;
}

export interface SpikeDot {
  ms: number;
  percent: number;
  trips: boolean;
  overCardLimit: boolean;
}

export interface Envelope {
  loadId: string;
  filterMs: number;
  oppPercent: number;
  tolerance: EnvelopePoint[];
  cardLimit: EnvelopePoint[];
  intelRows: EnvelopePoint[];
  spikes: SpikeDot[];
  sampledTrips: number;
  sampledOverCardLimit: number;
}

export interface SupplyOption {
  id: string;
  name: string;
  ratedW: number;
  tier: string;
  dellOption: boolean;
  note: string;
  bulkUf: number;
  loads: SupplyLoadRow[];
  marginMaps: MarginMap[];
  envelopes: Envelope[];
}

export interface SupplyLoad {
  id: string;
  name: string;
  dcW: number;
  note: string;
}

export interface SupplyAssumption {
  label: string;
  value: string;
  basis: string;
  url: string;
}

export interface SupplyResponse {
  title: string;
  intro: string;
  lesson: string;
  cardW: number;
  requiredSystemW: number;
  holdUpRequiredMs: number;
  targetTripsPerHour: number;
  loads: SupplyLoad[];
  options: SupplyOption[];
  assumptions: SupplyAssumption[];
  caveat: string;
}
