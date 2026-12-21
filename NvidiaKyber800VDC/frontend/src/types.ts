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
  // The two busbars' copper for the to-scale drawing (crossSection.ts).
  crossSection?: import("./crossSection").CrossSectionBlock | null;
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

// --- The power swing on the DC bus (DCI-043, backend app/swing_presets.py) ---

export interface SwingPresetInfo {
  id: string;
  name: string;
  summary: string;
}

export interface SwingSample {
  t: number;
  loadWatts: number;
  gridWatts: number;
  capacitorWatts: number;
  supercapacitorWatts: number;
  batteryWatts: number;
  capacitorJoules: number;
  supercapacitorJoules: number;
  batteryJoules: number;
  busVolts: number;
}

export interface SwingLayer {
  kind: "capacitor" | "supercapacitor" | "battery";
  label: string;
  band: string;
  tauSeconds: number;
  swingJoules: number;
  peakWatts: number;
  farads?: number | null;
  storedAtVMaxJoules?: number | null;
  suppliesIfUsable?: number | null;
  suppliesIfTotal?: number | null;
  cyclesPerYear?: number | null;
  depthLimit?: number | null;
  ratedForEnergyJoules?: number | null;
  lifeNRef?: number | null;
  lifeK?: number | null;
  lifeKAlt?: number | null;
  ratedForLifeJoules?: number | null;
  ratedForLifeAltJoules?: number | null;
  ratedJoules?: number | null;
  binding?: string | null;
  impliedCRate?: number | null;
  note: string;
}

export interface SwingResponse {
  preset: SwingPresetInfo;
  presets: SwingPresetInfo[];
  introTitle: string;
  intro: string;
  segments: { seconds: number; watts: number }[];
  periodSeconds: number;
  periodsShown: number;
  pHiWatts: number;
  pLoWatts: number;
  meanWatts: number;
  loadPpWatts: number;
  gridTauSeconds: number;
  gridPpWatts: number;
  gridMinWatts: number;
  gridMaxWatts: number;
  totalSwingJoules: number;
  fullSwingJoules: number;
  vNominal: number;
  vMin: number;
  vMax: number;
  designYears: number;
  layers: SwingLayer[];
  tauTable: { tauSeconds: number; gridPpWatts: number; storageSwingJoules: number }[];
  harmonics: { n: number; hertz: number; loadWatts: number; gridWatts: number }[];
  samples: SwingSample[];
  provenance: { basis: "nvidia" | "twin" | "illustrative"; title: string; text: string }[];
  limits: string[];
}

// --- A short on the DC bus (TI-044) ----------------------------------------
export interface FaultSample {
  t: number;
  currentAmps: number;
  stiffBusAmps: number;
  busVolts: number;
  rowVolts: number;
}

export interface FaultDevice {
  id: string;
  label: string;
  tripSeconds: number;
  peakAmps: number;
  ampsAtTrip: number;
  letThrough: number;
  busVolts: number;
  rowVolts: number;
  estimate: boolean;
  note: string;
}

export interface FaultRowDevice {
  id: string;
  label: string;
  tripSeconds: number;
}

export interface FaultSelectivity {
  device: string;
  row: string;
  selective: boolean;
}

export interface FaultOutcome {
  device: string;
  row: string;
  rideMs: number;
  clearSeconds: number;
  clearedBy: "branch" | "row";
  selective: boolean;
  peakAmps: number;
  letThrough: number;
  busVolts: number;
  rowVolts: number;
  belowMinimumMs: number;
  racksDown: number;
  summary: string;
}

export interface FaultConstant {
  label: string;
  value: number;
  unit: string;
  estimate: boolean;
  source: string;
}

export interface FaultProvenance {
  basis: "nvidia" | "computed" | "illustrative";
  title: string;
  text: string;
}

export interface FaultResponse {
  device: string;
  row: string;
  rideMs: number;
  inductanceUh: number;
  inductanceChoicesUh: number[];
  rideChoicesMs: number[];
  busVolts: number;
  minVolts: number;
  slopeAmpsPerUs: number;
  cfSlopeAmpsPerUs: number;
  cfBusVolts: number;
  prospectiveAmps: number;
  peakAmps: number;
  peakSeconds: number;
  busEmptySeconds: number;
  storedJoules: number;
  neighbourRacks: number;
  samples: FaultSample[];
  devices: FaultDevice[];
  rowDevices: FaultRowDevice[];
  selectivity: FaultSelectivity[];
  outcomes: FaultOutcome[];
  selected: FaultOutcome;
  constants: FaultConstant[];
  introTitle: string;
  intro: string;
  captionCurrent: string;
  captionVoltage: string;
  selectivityNote: string;
  provenance: FaultProvenance[];
  limits: string[];
}

// The breaker's race (DCI-258, GET /api/faultrace).
export interface RaceSample {
  t: number;
  amps: number;
  capVolts: number;
}

export interface RaceOpening {
  delayUs: number;
  tripUs: number;
  openUs: number;
  openAmps: number;
  linearAmps: number;
  inductorJoules: number;
  capReleasedJoules: number;
  resistorJoules: number;
  capVolts: number;
  letThrough: number;
}

export interface RaceSlow {
  openMs: number;
  peakAmps: number;
  capLetThrough: number;
  rectifierLetThrough: number;
  energyJoules: number;
}

export interface RaceCell {
  capMf: number;
  loopUh: number;
  regime: "underdamped" | "critical" | "overdamped";
  slopeAmpsPerUs: number;
  zOhms: number;
  damping: number;
  peakAmps: number;
  peakUs: number;
  storedJoules: number;
  samples: RaceSample[];
  sscb: RaceOpening[];
  mccb: RaceSlow;
}

export interface RaceSpread {
  loopUh: number;
  delayUs: number;
  leastAmps: number;
  mostAmps: number;
  spreadPercent: number;
  leastPeakAmps: number;
  mostPeakAmps: number;
}

export interface RaceInput {
  id: string;
  label: string;
  value: number;
  unit: string;
  tag: "source" | "derived" | "estimate";
  note: string;
}

export interface BreakerRaceResponse {
  title: string;
  intro: string;
  busVolts: number;
  ratedAmps: number;
  tripAmps: number;
  capChoicesMf: number[];
  loopChoicesUh: number[];
  delayChoicesUs: number[];
  defaultCapMf: number;
  defaultLoopUh: number;
  defaultDelayUs: number;
  mccbOpenMs: number;
  cells: RaceCell[];
  spreads: RaceSpread[];
  lowVoltage: {
    volts: number;
    ratedAmps: number;
    tripAmps: number;
    peakAmps: number;
    peakUs: number;
    storedJoules: number;
    peakShareOfRated: number;
    energyShare: number;
    reachesTrip: boolean;
  };
  lowVoltageNote: string;
  pageCircuit: {
    capMf: number;
    loopUh: number;
    ohms: number;
    peakAmps: number;
    peakUs: number;
    opening: RaceOpening;
  };
  pageCircuitNote: string;
  inputs: RaceInput[];
  caption: string;
  lesson: string;
  provenance: FaultProvenance[];
  limits: string[];
}
