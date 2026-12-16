import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Jetson AGX Thor visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "sensor"
  | "actuator"
  | "power"
  | "sensorlink"
  | "fieldbus"
  | "storage"
  | "cooling"
  | "gpu"
  | "vision"
  | "cpu"
  | "memory"
  | "radio"
  | "network"
  | "offboard";

export type Zone = "robot" | "carrier" | "module" | "radio" | "offboard";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface BoardRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Where the region is; the renderer outlines each zone from this field.
  tile: Zone;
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

export interface RobotAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: BoardRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type LoopPhase =
  | "tick"
  | "sense"
  | "ingest"
  | "reason"
  | "act"
  | "check"
  | "actuate"
  | "slack"
  // The loop-overruns failure scenario's last step.
  | "wait";

export interface LoopState {
  step: number;
  phase: LoopPhase;
  label: string;
  description: string;
  activeRegions: string[];
  elapsedUs: number;
  durationUs: number;
  cumulativeUs: number;
  slackUs: number;
  deadlinesMissed: number;
  networkHopsInLoop: number;
  moduleWatts: number;
  energyUj: number;
  cfDurationUs: number;
  cfCumulativeUs: number;
  cfOverrunUs: number;
  cfDeadlinesMissed: number;
  cfNetworkHops: number;
  cycleCost: number;
  // Only on the loop-overruns failure trace: time past the first deadline,
  // and the whole periods the cycle occupies so far.
  overrunUs?: number;
  periodsUsed?: number;
}

export interface PowerModeRow {
  capWatts: number;
  workUs: number;
  fitsPeriod: boolean;
  maxRateHz: number;
  source: string;
}

export interface LoopArithmetic {
  periodUs: number;
  rateHz: number;
  workUs: number;
  slackUs: number;
  onboardInferenceUs: number;
  remoteInferenceUs: number;
  codecUs: number;
  roundTripUs: number;
  offloadedTotalUs: number;
  offloadedOverrunUs: number;
  breakEvenRoundTripUs: number;
  energyPerCycleUj: number;
  averageWatts: number;
  envelopeMinWatts: number;
  envelopeMaxWatts: number;
  actionsPerChunk: number;
  powerModes: PowerModeRow[];
}

// GET /api/chunking: deadline or buffer (DCI-203).
export interface ChunkPlan {
  h: number;
  feasible: boolean;
  runsDry: boolean;
  gpuDuty: number;
  underrunProbability: number;
  overlapProbability: number;
  delayTicks: number | null;
  meanAgeMs: number | null;
  maxAgeMs: number | null;
  averageWatts: number | null;
}

export interface ChunkMode {
  id: string;
  label: string;
  inferenceMs: number;
  horizon: number;
  basis: string;
  syncMisses: { sigma: number; missProbability: number }[];
  maxReplanInterval: number;
  plans: ChunkPlan[];
}

export interface ChunkingResponse {
  periodMs: number;
  horizon: number;
  syncLimitMs: number;
  sigma: number;
  sigmaFromNvidiaSpread: number;
  evalDefaultHorizon: number;
  realtimeHorizon: number;
  intro: string;
  assumptions: string;
  ageNote: string;
  modes: ChunkMode[];
  buffers: {
    label: string;
    horizon: number;
    actionsPerSecond: number;
    maxHMaxn: number;
    maxH70w: number;
    basis: string;
  }[];
  correlation: {
    persistence: number;
    missProbability: number;
    twoInARowProbability: number;
    meanRunTicks: number;
    pairsPerHour: number;
  }[];
  sources: SourceLink[];
}

export interface LoopResponse {
  trace: LoopState[];
  viz?: Viz | null;
  arithmetic: LoopArithmetic;
  // Leveled landing prose for the loop page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
}

// One trace this twin can play (GET /api/scenarios).
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  // What is documented and what is this twin's reading.
  basis: string;
  sources: SourceLink[];
}

// A second model beside the policy (TI-040): GET /api/sharing.
export interface SharingBlock {
  lane: "policy" | "second";
  kind: "stage" | "call" | "alone" | "shared" | "blocking";
  startUs: number;
  endUs: number;
  late: boolean;
}

export interface SharingSchedule {
  id: "time-slice" | "run-to-completion" | "chunked";
  setting: string;
  callUs: number;
  waitUs: number;
  workUs: number;
  missed: boolean;
  missedDeadlines: number;
  overUs: number;
  horizon: number | null;
  runsDry: boolean;
  freeGpuUs: number | null;
  longestGapUs: number | null;
  blocks: SharingBlock[];
}

export interface SharingResponse {
  periodUs: number;
  windowUs: number;
  workUs: number;
  slackUs: number;
  callUs: number;
  breakEvenSharePermille: number;
  maxKernelUs: number;
  maxSharePermille: number;
  maxKernelInputUs: number;
  maxHorizon: number;
  timeSlice: SharingSchedule;
  runToCompletion: SharingSchedule;
  chunked: SharingSchedule;
  shareChoices: SharingSchedule[];
  kernelChoices: SharingSchedule[];
  horizonChoices: SharingSchedule[];
  partition: { label: string; computable: boolean; text: string };
  intro: string;
  assumption: string;
  limits: string;
  scheduling: string;
  timeSliceNote: string;
  runToCompletionNote: string;
  chunkedNote: string;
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
