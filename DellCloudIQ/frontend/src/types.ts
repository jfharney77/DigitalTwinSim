import type { Viz } from "@twinsim/twin-ui";
// Wire types for the CloudIQ / Dell AIOps visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase. The shapes are renamed for the SaaS domain (PlatformMap /
// PlatformRegion / PipelineState) but are wire-compatible with the hardware
// twins' ChassisAnatomy / ChassisRegion / PowerOnState.

export type RegionKind =
  | "source"
  | "gateway"
  | "ingest"
  | "analytics"
  | "security"
  | "insight"
  | "assistant"
  | "action";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface PlatformRegion {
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

export interface PlatformMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PlatformRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PipelinePhase =
  | "idle"
  | "collect"
  | "transmit"
  | "ingest"
  | "analyze"
  | "detect"
  | "surface"
  | "assist"
  | "notify"
  // The "connected, but no data" failure scenario's own phases.
  | "register"
  | "handshake"
  | "blocked"
  | "starved"
  | "stale"
  | "repair"
  | "backfill"
  | "resume";

// "no-data": nothing has arrived, so there is no score to show (a grey dash).
export type ScoreState = "fresh" | "no-data";

export interface PipelineState {
  step: number;
  phase: PipelinePhase;
  label: string;
  description: string;
  activeRegions: string[];
  progressPercent: number;
  healthScore: number;
  dataPoints: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Additive, for failure scenarios; the healthy trace carries the defaults.
  failedRegions: string[];
  scoreState: ScoreState;
  minutesWithoutData: number;
  backlogPoints: number;
}

export interface PipelineResponse {
  trace: PipelineState[];
  viz?: Viz | null;
  scenario: string;
  // Data points in one five-minute batch (illustrative): the pile's unit.
  pointsPerInterval: number;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  // The pipeline page's opening paragraph and the counters note, leveled.
  intro: string;
  note: string;
  heroField: string;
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

// --- capacity forecast (DCI-183) -------------------------------------------

export type CapacitySeriesId = "capacity-forecast" | "growth-step";

export interface CapacityDay {
  day: number;
  usedTb: number;
  p10: number | null;
  p50: number | null;
  p90: number | null;
}

export interface CapacityForecast {
  day: number;
  headroomTb: number;
  muHat: number;
  sigmaHat: number;
  windowDays: number;
  daysToFullMedian: number | null;
  daysToFullP10: number | null;
  daysToFullP90: number | null;
  plainDaysToFull: number | null;
  pFullWithinLead: number;
  orderNow: boolean;
  regimeChangeDay: number | null;
}

export interface CapacityRule {
  id: string;
  label: string;
  orderDay: number | null;
  runOut: number;
  medianSpareDays: number;
  medianOrderDay: number | null;
}

export interface CapacityOneDay {
  headroomTb: number;
  plainDays: number;
  known: number;
  n365: number;
  n90: number;
  n30: number;
}

export interface CapacityResponse {
  series: CapacitySeriesId;
  title: string;
  intro: string;
  leadDays: number;
  alpha: number;
  capacityTb: number;
  mu: number;
  sigma: number;
  muAfter: number | null;
  stepDay: number | null;
  historyDays: number;
  fillDay: number;
  alarmDay: number | null;
  orderDay: number | null;
  days: CapacityDay[];
  forecast: CapacityForecast;
  rules: CapacityRule[];
  paths: number;
  oneDay: CapacityOneDay[];
  alphaNote: string;
  cusumNote: string;
  honesty: string;
}

// The false-alarm page (TI-049).
export interface AlarmRequest {
  systems: number;
  metrics: number;
  sigma: number;
  persist: number;
  rho: number;
  cycle: number;
  shift: number;
  spike: number;
}

export interface AlarmPersistRow {
  persist: number;
  flagsPerDay: number;
  alarmsPerDay: number;
  shiftDelayMinutes: number;
  spikeDelayMinutes: number;
  oneSampleSpikeCaught: number | null;
}

export interface AlarmMarks {
  outside: number[];
  flagged: number[];
}

export interface AlarmResponse extends AlarmRequest {
  intervalSeconds: number;
  samplesPerDay: number;
  tailProbability: number;
  flagsPerDay: number;
  alarmsPerDay: number;
  persistRows: AlarmPersistRow[];
  sigmaRows: { sigma: number; flagsPerDay: number; shiftDelayMinutes: number }[];
  rhoRows: { rho: number; flagsPerDaySingle: number; flagsPerDay: number }[];
  cycleCase: {
    flatFlagsPerDay: number;
    seasonalFlagsPerDay: number;
    fittedHalfWidth: number;
    fittedFlatFlagsPerDay: number;
  } | null;
  series: number[];
  load: number[];
  spikeSlot: number;
  shiftSlot: number;
  flatMarks: AlarmMarks;
  seasonalMarks: AlarmMarks;
  heading: string;
  intro: string;
  countNote: string;
  persistNote: string;
  rhoNote: string;
  cycleNote: string;
  delayNote: string;
  honesty: string;
  dellNote: string;
  source: { label: string; url: string };
}
