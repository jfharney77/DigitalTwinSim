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
  // Only in ?scenario=surge (DCI-273).
  | "surge"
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

// GET /api/scenarios: the selectable traces, the fitted build's first.
export interface Scenario {
  id: string;
  name: string;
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

// GET /api/spikes (DCI-273): how high and how long a card may spike before a
// modelled over-power protection trips. The protection is an estimate.
export interface SpikeColumn {
  durationMs: number;
  protectionMultiple: number | null;
  envelopePercent: number;
  envelopeMultiple: number;
  envelopeOtherPercent: number | null;
  envelopeOtherMultiple: number | null;
  cardAllowance: number;
  binding: "protection" | "envelope";
  allowanceTripsProtection: boolean;
  allowanceOutsideEnvelope: boolean;
}

export interface SpikeCurvePoint {
  durationMs: number;
  protectionMultiple: number | null;
  envelopeMultiple: number;
  cardAllowance: number;
}

export interface TrainPeak {
  multiple: number;
  spikeMs: number;
  periodMs: number;
  lowMultiple: number;
  firstPeakWatts: number;
  settledPeakWatts: number;
  settledPercentOfRating: number;
  trips: boolean;
}

export interface SpikeBuild {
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
  baseWatts: number;
  loadPercent: number;
  marginWatts: number;
  steadyMultiple: number;
  envelopeColumn: "small" | "large";
  cardColumn: "total" | "slot";
  fitted: boolean;
  columns: SpikeColumn[];
  curve: SpikeCurvePoint[];
  critical: { multiple: number; durationMs: number | null }[];
  trains: TrainPeak[];
  passingThreshold: number;
  passingMultiples: (number | null)[];
  passingAllowanceTrips: boolean;
  finding: string;
}

export interface SweepRow {
  threshold: number;
  tauMs: number;
  isDefault: boolean;
  passesSmallTest: boolean;
  passesLargeTest: boolean;
  cells: { psuId: string; cpuId: string; gpuId: string; multiples: (number | null)[] }[];
}

export interface SpikesResponse {
  title: string;
  intro: string;
  threshold: number;
  tauMs: number;
  durationsMs: number[];
  builds: SpikeBuild[];
  envelope: { durationMs: number; smallPercent: number; largePercent: number; dutyPercent: number }[];
  envelopeSource: string;
  cardSource: string;
  sweep: SweepRow[];
  testPeaks: {
    durationMs: number;
    dutyPercent: number;
    smallPeak: number;
    largePeak: number;
    smallTrips: boolean;
    largeTrips: boolean;
  }[];
  minimumThresholds: { tauMs: number; small: number; large: number }[];
  surge: {
    psuRatingWatts: number;
    multiple: number;
    durationMs: number;
    baseWatts: number;
    spikeWatts: number;
    filteredPeakWatts: number;
    thresholdWatts: number;
    trips: boolean;
    text: string;
  };
  droopSurplusWatts: number;
  droopDurationMs: number;
  droopLimitVolts: number;
  droop: { capacitanceMicrofarads: number; volts: number; withinRegulation: boolean; estimated: boolean }[];
  estimates: { name: string; value: number; unit: string; estimated: boolean; source: string }[];
  notes: string;
}

// The Pro Precision 7 T1 (GET /api/t1, DCI-297).
export interface T1Cell {
  restWatts: number;
  allowanceWatts: number;
  turboHeldWatts: number;
  refused: boolean;
  cpuPeakWatts: number;
  dcWatts: number;
  headroomWatts: number;
  overBudgetWatts: number;
}

export interface T1Row {
  supplyId: string;
  supplyName: string;
  ratingWatts: number;
  cardId: string;
  cardName: string;
  cardWatts: number;
  comingSoon: boolean;
  cells: T1Cell[];
}

export interface T1Preset {
  id: string;
  name: string;
  supplyName: string;
  cpuName: string;
  cpuBaseWatts: number;
  // Null, with cell, where Intel's maximum turbo was not read.
  cpuTurboWatts: number | null;
  cardName: string;
  allowanceWatts: number;
  cell: T1Cell | null;
}

export interface T1Comparison {
  machine: string;
  supplyName: string;
  ratingWatts: number;
  cpuName: string;
  cardName: string;
  cell: T1Cell;
}

export interface T1Efficiency {
  dcWatts: number;
  platinumLoadPercent: number;
  platinumEfficiencyPercent: number;
  platinumWallWatts: number;
  bronzeLoadPercent: number;
  bronzeEfficiencyPercent: number;
  bronzeWallWatts: number;
  differenceWatts: number;
  hoursPerYear: number;
  kwhPerYear: number;
}

export interface T1Fact {
  label: string;
  value: string;
  source: string;
  url: string;
  estimated: boolean;
}

export interface T1Response {
  title: string;
  intro: string;
  enforce: boolean;
  rule: string;
  cpuName: string;
  cpuBaseWatts: number;
  cpuTurboWatts: number;
  restsWatts: number[];
  rows: T1Row[];
  presets: T1Preset[];
  comparison: T1Comparison;
  efficiency: T1Efficiency;
  facts: T1Fact[];
  notPublished: string[];
  notes: string;
}
