import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Jetson Orin Nano Super visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "os"
  | "mode"
  | "governor"
  | "cpu"
  | "gpu"
  | "memory"
  | "regulator"
  | "storage"
  | "cooling"
  | "power"
  | "io";

export type Zone = "software" | "module" | "carrier";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface KitRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Software, the module, or the carrier board; the renderer outlines
  // each zone from this field.
  zone: Zone;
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

export interface KitAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: KitRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type ModePhase =
  | "off"
  | "boot"
  | "load"
  | "low"
  | "switch"
  | "high"
  | "steady"
  | "restore"
  // The model-does-not-fit failure scenario's own phases.
  | "attempt"
  | "retry"
  | "fallback"
  // The fan-stops failure scenario's own phases.
  | "fan-stop"
  | "climb"
  | "trip"
  | "retreat";

// One row of the power-mode table (NVIDIA's documentation).
export interface PowerMode {
  id: string;
  name: string;
  nvpmodelId: number;
  config: "original" | "super";
  budgetWatts: number | null;
  cpuCoresOnline: number;
  cpuMaxMhz: number;
  gpuMaxMhz: number;
  memoryMaxMhz: number;
  regionId: string | null;
  // The most tokens per second the row's memory clock allows the model.
  ceilingTokS: number | null;
}

// One column of the two-roof chart (backend/app/engine.py rate_roof).
export interface RateRow {
  modeId: string;
  name: string;
  gpuMaxMhz: number;
  memoryMaxMhz: number;
  bandwidthGbS: number;
  ceilingTokS: number;
  ceilingSmallTokS: number;
  gpuLineTokS: number;
  measuredTokS: number | null;
  memoryRuledTokS: number | null;
}

export interface RateRoof {
  weightsGb: number;
  smallerWeightsGb: number;
  rows: RateRow[];
  title: string;
  caption: string;
}

export interface ModeState {
  step: number;
  phase: ModePhase;
  label: string;
  description: string;
  activeRegions: string[];
  powered: boolean;
  powerMode: string;
  nvpmodelId: number;
  modeBudgetWatts: number;
  cpuCoresOnline: number;
  cpuMaxMhz: number;
  gpuMaxMhz: number;
  memoryMaxMhz: number;
  // The module ledger's four columns.
  cpuWatts: number;
  gpuWatts: number;
  memoryWatts: number;
  socWatts: number;
  moduleWatts: number;
  headroomWatts: number;
  // The hero counters: zero on every step.
  wattsOverModeBudget: number;
  hardwareChanged: number;
  // The counter that is allowed to move.
  settingsChanged: number;
  partsCount: number;
  carrierWatts: number;
  kitWatts: number;
  tokensPerSecond: number;
  tokensPerJoule: number;
  memoryTotalGb: number;
  memoryUsedGb: number;
  memoryFreeGb: number;
  junctionTempC: number;
  throttled: boolean;
  fanPercent: number;
  elapsedMinutes: number;
  cycleCost: number;
  // Failure-scenario fields; all at their nothing-is-wrong defaults on the
  // healthy trace (backend/app/scenarios.py).
  memoryRequestedGb: number;
  memoryShortGb: number;
  loadsRefused: number;
  modelName: string;
}

export interface PowerModeResponse {
  trace: ModeState[];
  viz?: Viz | null;
  modes: PowerMode[];
  memoryTotalGb: number;
  throttleTripC: number;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  scenario: string;
  // Healthy session only; null on the failure scenario.
  rateRoof: RateRoof | null;
}

// One selectable trace (GET /api/scenarios), leveled like the step text.
export interface Scenario {
  id: string;
  name: string;
  summary: string;
  introTitle: string;
  intro: string;
  telemetryNote: string;
  phases: string[];
  sources: SourceLink[];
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

// GET /api/decode (DCI-343): where a token's time goes, by a model fitted
// to NVIDIA's two published rates. An estimate beside the trace's line.
export interface DecodeConstant {
  value: number;
  unit: string;
  source: string;
  estimated: boolean;
}

export interface DecodeModel {
  weightGb: DecodeConstant;
  bytesScale: DecodeConstant;
  gSMhz: DecodeConstant;
  hSMhz: DecodeConstant;
  kvBytesPerCtxToken: DecodeConstant;
}

export interface RateBreakdown {
  modeId: string;
  name: string;
  memoryMaxMhz: number;
  gpuMaxMhz: number;
  cpuMaxMhz: number;
  bandwidthGbS: number;
  memoryMs: number;
  gpuMs: number;
  cpuMs: number;
  totalMs: number;
  rate: number;
  rateLow: number;
  rateHigh: number;
  measuredTokS: number | null;
  gpuLineTokS: number | null;
  moduleWatts: number | null;
  joulesPerToken: number | null;
}

export interface GainSplit {
  beforeId: string;
  afterId: string;
  gain: number;
  memoryShare: number;
  gpuShare: number;
}

export interface ContextRow {
  context: number;
  bytesGb: number;
  rates: Record<string, number>;
}

export interface DecodeFitRow {
  label: string;
  bytesGb: number;
  gSMhz: number;
  hSMhz: number;
  residualOriginal: number;
  residualMaxn: number;
  rate15w: number;
  rate25w: number;
  ratio: number;
  admitted: boolean;
}

export interface DecodeReport {
  title: string;
  caption: string;
  tension: string;
  model: DecodeModel;
  rows: RateBreakdown[];
  splits: GainSplit[];
  contexts: ContextRow[];
  fits: DecodeFitRow[];
  exactFitGb: number;
  envelopeLowGb: number;
  envelopeHighGb: number;
  residualLimit: number;
  ratioModel: number;
  ratioLine: number;
  energyPremiumModel: number;
  energyPremiumLine: number;
  overlappedBytesGb: number;
  overlappedRate25w: number;
  overlappedRatio: number;
  sources: SourceLink[];
}
