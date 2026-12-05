import type { Viz } from "@twinsim/twin-ui";
import type { FlowPathData } from "@twinsim/twin-ui";
// Wire types for the NVIDIA 800 VDC / Kyber visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "grid"
  | "acdc"
  | "protection"
  | "busway"
  | "storage"
  | "feed"
  | "busbar"
  | "dcdc"
  | "vrm"
  | "load"
  | "ghost";

export type Zone = "facility" | "row" | "rack";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface PathRegion {
  id: string;
  kind: RegionKind;
  zone: Zone;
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

export interface PathAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PathRegion[];
  // Region ids in the order the megawatt passes through them.
  powerPath: string[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where coolant, power or data travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
}

export type StageKind = "transform" | "acdc" | "dcac" | "dcdc" | "conductor";

export interface LedgerRow {
  id: string;
  label: string;
  kind: StageKind;
  zone: Zone;
  fromLabel: string;
  toLabel: string;
  inWatts: number;
  outWatts: number;
  lossWatts: number;
  efficiencyPermille: number | null;
  regionId: string | null;
}

export type PowerPathPhase =
  | "off"
  | "grid"
  | "rectify"
  | "protect"
  | "busway"
  | "rack"
  | "stepdown"
  | "load"
  | "steady";

export interface PowerPathState {
  step: number;
  // Failure scenario only (rectifier-trips).
  failedRegions?: string[];
  rectifierModulesTotal?: number;
  rectifierModulesOnline?: number;
  rectifierCapacityWatts?: number;
  storageWatts?: number;
  supplyWatts?: number;
  ledgerGapWatts?: number;
  deliveredShortfallWatts?: number;
  phase: PowerPathPhase;
  label: string;
  description: string;
  activeRegions: string[];
  busVolts: number;
  insulationVerified: boolean;
  busbarWatts: number;
  gridWatts: number;
  deliveredWatts: number;
  lossWatts: number;
  busbarAmps: number;
  conversionStages: number;
  // Exists to be zero: no AC-to-DC conversion inside the compute rack.
  inRackAcDcConversions: number;
  conductorMm2: number;
  busbarCopperKg: number;
  // The 54 V counterfactual at the same busbar power.
  cfGridWatts: number;
  cfLossWatts: number;
  cfBusbarAmps: number;
  cfConversionStages: number;
  cfInRackAcDcConversions: number;
  cfConductorMm2: number;
  cfBusbarCopperKg: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface Arithmetic {
  ratedBusbarWatts: number;
  busVolts: number;
  cfBusVolts: number;
  currentDensityAPerMm2: number;
  busbarLengthM: number;
  gridWatts: number;
  cfGridWatts: number;
  deliveredWatts: number;
  cfDeliveredWatts: number;
  endToEndPercent: number;
  cfEndToEndPercent: number;
}

// One trace the twin can play (GET /api/scenarios).
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  // What is documented and what is this twin's reading.
  basis: string;
  sources: { label: string; url: string }[];
}

export interface PowerPathResponse {
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
  trace: PowerPathState[];
  viz?: Viz | null;
  ledger: LedgerRow[];
  cfLedger: LedgerRow[];
  arithmetic: Arithmetic | null;
  // Leveled landing prose (backend/app/anatomy.py).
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

// GET /api/counterfactual: the other machine as a map, for the side-by-side
// view. Same regions in the same places, roles swapped.
export interface Counterfactual {
  baseTitle: string;
  title: string;
  note: string;
  captions: string[];
  anatomy: PathAnatomy;
  litWith: Record<string, string[]>;
}

// --- the lab inputs (future_enhancements/27) --------------------------------

// What a reader sets in a lab: the distribution voltage, the four stage
// efficiencies (parts per thousand) and the power entering the rack busbar.
// Mirrors backend/app/models.py `Scenario`; the bounds are enforced there.
export interface Scenario {
  busVolts: number;
  busbarWatts: number;
  rectifierPermille: number;
  buswayPermille: number;
  dcdcPermille: number;
  vrmPermille: number;
}

// The run's steady state, read off its ledger.
export interface RunSummary {
  busVolts: number;
  busbarWatts: number;
  gridWatts: number;
  deliveredWatts: number;
  lossWatts: number;
  busbarLossWatts: number;
  ledgerGapWatts: number;
  busbarAmps: number;
  conductorMm2: number;
  busbarCopperKg: number;
  endToEndPercent: number;
  pointsSpent: number;
  upstreamPoints: number;
  downstreamPoints: number;
}

// POST /api/powerpath: the default trace's shape, plus the inputs and totals.
export interface RunResponse extends PowerPathResponse {
  inputs: Scenario;
  summary: RunSummary;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  explanation: string;
}
