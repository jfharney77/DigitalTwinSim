// Wire types for the AI Factory capstone simulator. These mirror the
// pydantic models in backend/app/models.py (snake_case → camelCase).

export type FabricType = "spectrum-x" | "quantum-ib";
export type Cooling = "liquid" | "air";

export const GPU_WATT_TIERS = [700, 1000, 1200];

export interface ComputeBlock {
  racks: number;
  gpusPerRack: number;
  gpuPeakW: number;
}

export interface FabricBlock {
  type: FabricType;
  oversubscription: number;
}

export interface DataBlock {
  storageGbps: number;
}

// How the facility sheds load at its budget: through the GPU clock (the
// backend's default) or by the older linear cut in utilization.
export type CapMode = "clock" | "utilization";

export interface FacilityBlock {
  mwBudget: number;
  cooling: Cooling;
  // Optional so a build that never names it posts the same body as before;
  // the backend defaults to "clock".
  capMode?: CapMode;
}

export interface ResilienceBlock {
  checkpointIntervalMin: number;
  restartMin: number;
  gpuMtbfH: number;
  // TI-083: absent on the wire while the spare pool is unlimited.
  spareGpus?: number | null;
  spareUnitGpus?: number;
  repairH?: number;
}

export interface CostBlock {
  usdPerKwh: number;
  capexMusdPerRack: number;
  amortizationYears: number;
}

export interface FactoryConfig {
  compute: ComputeBlock;
  fabric: FabricBlock;
  data: DataBlock;
  facility: FacilityBlock;
  resilience: ResilienceBlock;
  costs: CostBlock;
  // DCI-073: absent on the wire while it holds the default (off).
  softErrors?: SoftErrorBlock;
}

export type SdcDetector = "replica-hash" | "loss-spike" | "both" | "replay";

export interface SoftErrorBlock {
  enabled: boolean;
  site: { altitudeM: number; geomagFactor: number; solarFactor: number };
  verify: { everyKCheckpoints: number; costS: number; detector: SdcDetector; keepVerified: number };
  benignFraction: number;
  postReductionShare: number;
  largeMagnitudeShare: number;
}

export const DEFAULT_SOFT_ERRORS: SoftErrorBlock = {
  enabled: false,
  site: { altitudeM: 0, geomagFactor: 1, solarFactor: 1 },
  verify: { everyKCheckpoints: 32, costS: 30, detector: "replica-hash", keepVerified: 3 },
  benignFraction: 0.5, postReductionShare: 0.6, largeMagnitudeShare: 0.1,
};

export interface SoftErrorReport {
  altitudeM: number;
  fluxNCm2H: number;
  fAlt: number;
  rawFitGpu: number;
  dueFitGpu: number;
  sdcFitGpu: number;
  clusterDueEveryH: number;
  clusterSdcEveryH: number;
  mHwH: number;
  mTotalH: number;
  intervalMin: number;
  intervalWithDueMin: number;
  q: number;
  detectorBlind: boolean;
  vStarH: number | null;
  kStar: number | null;
  windowH: number;
  sdcWastePct: number | null;
  sdcWasteBestPct: number | null;
  keepNeeded: number | null;
  keepOk: boolean;
  escapeProb: number;
  note: string;
}

export interface TrainingJob {
  tokensPerGpuS: number;
  dataGbpsPerGpu: number;
  stateGbPerGpu: number;
  rampH: number;
  // Share of a step that does not slow with the clock; backend default 0.3.
  memBoundFraction?: number;
}

export type EventAction =
  | "degrade-storage"
  | "restore-storage"
  | "warm-day"
  | "end-warm-day"
  | "fail-gpus"
  | "curtail" // DCI-295: value is the fraction of facility MW to shed
  | "end-curtail";

export type CurtailMethod = "clock" | "shrink" | "stop";

export interface SimEvent {
  atH: number;
  action: EventAction;
  value?: number | null;
  // DCI-295, on "curtail" only. Absent means 0 minutes and "clock".
  noticeMin?: number;
  method?: CurtailMethod;
}

export interface CurtailState {
  method: CurtailMethod;
  targetMw: number;
  deliveredMw: number;
  met: boolean;
  gpusIdled: number;
  tokensLostB: number;
}

export interface CurtailSummary {
  method: CurtailMethod;
  requestedFraction: number;
  noticeMin: number;
  baselineMw: number;
  targetMw: number;
  peakDeliveredMw: number;
  met: boolean;
  hours: number;
  facilityCutFraction: number;
  gpuCutFraction: number;
  baselineTokensPerS: number;
  tokensLostB: number;
  lostFactoryHours: number;
  restarts: number;
  rewindB: number;
  checkpointedOnNotice: boolean;
  minClockFraction: number;
  clockFloorHit: boolean;
  maxGpusIdled: number;
}

export interface CurtailRow {
  method: CurtailMethod;
  played: boolean;
  met: boolean;
  targetMw: number;
  peakDeliveredMw: number;
  facilityCutFraction: number;
  gpuCutFraction: number;
  tokensLostB: number;
  lostFactoryHours: number;
  restarts: number;
  rewindB: number;
  maxGpusIdled: number;
  idledFraction: number;
  minClockFraction: number;
  clockFloorHit: boolean;
}

export interface CurtailReport {
  requestedFraction: number;
  noticeMin: number;
  hours: number;
  baselineMw: number;
  rows: CurtailRow[];
  cheapest: CurtailMethod | null;
  clockForRequest: number | null;
  speedForRequest: number | null;
  idledForRequest: number;
  clockFloorCut: number;
  clockFloorSpeed: number;
  about: string;
}

export interface Scenario {
  config: FactoryConfig;
  job: TrainingJob;
  durationH: number;
  events: SimEvent[];
}

export type RuleLevel = "ok" | "warning" | "error";

export interface Validation {
  ruleId: string;
  level: RuleLevel;
  message: string;
  source: string;
}

export type Phase = "procure" | "install" | "bringup" | "train";

export interface SimState {
  tH: number;
  phase: Phase;
  gpusInstalled: number;
  gpusOnline: number;
  tokensPerS: number;
  tokensTotalB: number;
  gpuIdleDataPct: number;
  usdPerMtok: number;
  pue: number;
  facilityMw: number;
  gpuUtilPct: number;
  dataUtilPct: number;
  fabricEffPct: number;
  overheadPct: number;
  storageDemandGbps: number;
  storageSupplyGbps: number;
  gpuMw: number;
  fabricMw: number;
  storageMw: number;
  otherMw: number;
  itMw: number;
  mwBudget: number;
  powerCapped: boolean;
  // GPU clock as a fraction of full; 1 unless the cap acts through it.
  clockFraction: number;
  failuresCum: number;
  costUsdM: number;
  regionStatus: Record<string, number>;
  limitingRegions: string[];
  sparesFree?: number;
  curtailment?: CurtailState; // DCI-295: while a curtailment is in force
  gpusInRepair?: number;
}

export interface LogEntry {
  tH: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  timeToFirstTokenH: number;
  tokensTotalB: number;
  avgIdleDataPct: number;
  avgPue: number;
  usdPerMtok: number;
  peakFacilityMw: number;
  failures: number;
  powerCappedHours: number;
  sdcEvents?: number;
  sdcDetected?: number;
  sdcEscaped?: number;
  spareShortfallH?: number;
  curtailment?: CurtailSummary; // DCI-295: with a curtail event only
}

export interface SpareRow {
  units: number;
  gpus: number;
  pShort: number;
  runShortfallH: number;
  runUsdPerMtok: number | null;
  avgUsdPerMtok: number | null;
  waitUsdPerMtok: number | null;
}

export interface SparesReport {
  meanInRepair: number;
  unitGpus: number;
  repairH: number;
  chosenGpus: number;
  rows: SpareRow[];
  bestUnitsContinue: number | null;
  bestUnitsWait: number | null;
  about: string;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
  softErrors?: SoftErrorReport;
  spares?: SparesReport;
  curtailment?: CurtailReport;
}

export type RegionKind =
  | "operations" | "compute" | "fabric" | "data"
  | "power" | "cooling" | "resilience";

export interface FactoryRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface FactoryMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: FactoryRegion[];
  overview: string;
  intro: string;
  sources: { label: string; url: string }[];
}

export interface FactoryPreset {
  id: string;
  name: string;
  blurb: string;
  config: FactoryConfig;
}

export interface JobPreset {
  id: string;
  name: string;
  job: TrainingJob;
}

export interface GuidedScenario {
  id: string;
  title: string;
  narration: string[];
  question: string;
  scenario: Scenario;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  inputs: string[];
  explanation: string;
}

export interface ConstantInfo {
  value: number;
  unit: string;
  source: string;
  estimated: boolean;
  blurb: string;
}

export interface ConstantsResponse {
  constants: Record<string, ConstantInfo>;
}

// --- The balancer (POST /api/balance, DCI-009) --------------------------------

export type BalanceKnob = "storage" | "fabric" | "racks" | "checkpoint";
export type BalanceConstraint = "data" | "fabric" | "power" | "failures";

export interface BalanceRequest {
  config: FactoryConfig;
  job: TrainingJob;
  durationH: number;
  objective?: "tokens-per-dollar";
  budget?: { mw?: number | null; usdPerMtok?: number | null };
}

export interface BalanceKnobs {
  racks: number;
  storageGbps: number;
  oversubscription: number;
  checkpointIntervalMin: number;
}

export interface BuildMetrics {
  tokensB: number;
  costUsdM: number;
  usdPerMtok: number | null;
  idleDataPct: number;
  fabricLossPct: number;
  overheadPct: number;
  peakFacilityMw: number;
  steadyFacilityMw: number;
  mwBudget: number;
  powerCappedHours: number;
  feasible: boolean;
}

export interface BalanceAlternative {
  knob: BalanceKnob;
  direction: "up" | "down";
  size: string;
  knobs: BalanceKnobs | null;
  tokensB: number | null;
  usdPerMtok: number | null;
  idleDataPct: number | null;
  gainPct: number | null;
  verdict: string;
}

export interface BalanceStep {
  index: number;
  knob: BalanceKnob;
  direction: "up" | "down";
  constraint: BalanceConstraint;
  forced: boolean;
  before: BalanceKnobs;
  after: BalanceKnobs;
  metricsBefore: BuildMetrics;
  metrics: BuildMetrics;
  gainPct: number | null;
  narration: string;
}

export interface CheckpointReport {
  tCkptS: number;
  mtbfClusterH: number;
  youngDalyMin: number;
  refinedMin: number;
  chosenMin: number;
  startMin: number;
  bound: "min" | "max" | null;
  within20Pct: boolean;
  note: string;
}

export interface BalanceResult {
  status: "balanced" | "already-balanced" | "no-feasible-build" | "no-training-hours";
  label: string;
  startKnobs: BalanceKnobs;
  start: BuildMetrics;
  steps: BalanceStep[];
  finalKnobs: BalanceKnobs | null;
  final: BuildMetrics | null;
  finalConfig: FactoryConfig | null;
  neighbours: BalanceAlternative[];
  locallyOptimal: boolean;
  checkpoint: CheckpointReport | null;
  evaluations: number;
  headline: string;
  notes: string[];
}
