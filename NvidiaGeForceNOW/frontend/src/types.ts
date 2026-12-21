import type { Viz } from "@twinsim/twin-ui";
// Wire types for the GeForce NOW visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "display"
  | "decoder"
  | "ghost"
  | "input"
  | "downlink"
  | "uplink"
  | "edge"
  | "encoder"
  | "gpu"
  | "facility"
  | "game"
  | "storage";

export type Zone = "device" | "network" | "cloud";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface StackRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which side of the link the region is on; the renderer outlines each
  // zone from this field.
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

export interface StackAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: StackRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type StreamPhase =
  | "idle"
  | "connect"
  | "launch"
  | "input"
  | "render"
  | "encode"
  | "downlink"
  | "decode"
  | "photon"
  | "steady"
  | "degrade"
  | "adapt"
  // Failure scenario only (backend/app/scenarios.py).
  | "starve"
  | "end";

export type SessionStatus = "none" | "starting" | "streaming" | "ended";

export interface StreamState {
  step: number;
  phase: StreamPhase;
  label: string;
  description: string;
  activeRegions: string[];
  sessionStatus: SessionStatus;
  streamWidth: number;
  streamHeight: number;
  streamFps: number;
  // The millisecond ledger, in integer microseconds: what the followed
  // click has spent in each stage so far. roundTripUs is their exact sum.
  inputUs: number;
  uplinkUs: number;
  renderUs: number;
  encodeUs: number;
  downlinkUs: number;
  decodeUs: number;
  displayUs: number;
  roundTripUs: number;
  networkUs: number;
  queueDelayUs: number;
  // The bit ledger.
  rawMbps: number;
  bitrateMbps: number;
  compressionRatio: number;
  linkCapacityMbps: number;
  inputUpKbps: number;
  // Frames against the deadline; framesPastDeadline is the queue model's.
  framesSent: number;
  framesPastDeadline: number;
  // Failure scenario only; 0 on every step of the happy path.
  framesDropped: number;
  // The hero counters that are zero on every step, and their other columns.
  gameDataOnDeviceGb: number;
  gameDataInCloudGb: number;
  renderWattsAtDevice: number;
  cloudWatts: number;
  deviceFrameMb: number;
  cycleCost: number;
  // Present only on GET /api/jitter's trace (DCI-140).
  jitterMeanUs?: number;
  jitterBufferUs?: number;
  // Expected late frames from jitter alone, beyond framesPastDeadline.
  expectedLateFrames?: number;
}

export interface Arithmetic {
  localRoundTripUs: number;
  // The local round trip stage by stage, keyed by the engine's stage names
  // (input, uplink, render, encode, downlink, decode, display).
  localLedgerUs: Record<string, number>;
  roundTripAtLimitUs: number;
  networkLimitUs: number;
  lateFramesWithoutAdapting: number;
  stallWithoutAdaptingUs: number;
  slackUs: number;
  reactionFrames: number;
  bitsPerPixelRaw: number;
}

export interface Scenario {
  id: string;
  name: string;
  summary: string;
  introTitle: string;
  intro: string;
  // What is documented and what is this twin's reading.
  basis: string;
  phases: string[];
  sources: SourceLink[];
}

// GET /api/counterfactual: the other machine's map (backend/app/counterfactual.py).
export interface Counterfactual {
  baseTitle: string;
  title: string;
  note: string;
  captions: string[];
  anatomy: StackAnatomy;
  litWith: Record<string, string[]>;
}

export interface StreamResponse {
  trace: StreamState[];
  scenario: string;
  viz?: Viz | null;
  arithmetic: Arithmetic;
  // Leveled landing prose for the stream page (backend/app/anatomy.py).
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

// GET /api/jitter?path= (DCI-140): the jitter buffer sized from the path.
export type PathId = "none" | "wired" | "wifi-busy";

export interface JitterPath {
  id: PathId;
  name: string;
  meanJitterUs: number;
  slackUs: number;
  slackFrames: number;
  extraDisplayUs: number;
  latePerFrameAtToday: number;
  basis: string;
}

export interface JitterRow {
  meanJitterUs: number;
  latePerFrameAtToday: number;
  latePerSecondAtToday: number;
  secondsBetweenLateAtToday: number;
  slackExactUs: number;
  frames120: number;
  slack120Us: number;
  frames360: number;
  slack360Us: number;
  slackLognormalUs: number;
}

export interface DegradeTerm {
  meanJitterUs: number;
  queueWaitsUs: number[];
  queueLate: number;
  expectedFromJitter: number;
}

export interface JitterResponse {
  path: PathId;
  target: number;
  fps: number;
  todaySlackUs: number;
  paths: JitterPath[];
  table: JitterRow[];
  lognormalSigma: number;
  degradeWindow: DegradeTerm[];
  adaptive: { frame: number; trueMeanUs: number; estimateUs: number; slackFrames: number; slackUs: number }[];
  adaptiveAlpha: number;
  adaptiveHoldFrames: number;
  note: string;
  trace: StreamState[];
  arithmetic: Arithmetic;
}

// GET /api/datacap (TI-073): the month's data by stream rung against a cap.
export interface DataCapRung {
  id: string;
  label: string;
  width: number;
  height: number;
  fps: number;
  bitrateMbps: number;
  gbPerHour: number;
  monthGb: number;
  totalGb: number;
  hoursToCap: number;
  fitsCap: boolean;
  requiredMbps: number | null;
  requiredGbPerHour: number | null;
  requiredMonthGb: number | null;
}

export interface DataCapResponse {
  hours: number;
  capGb: number;
  otherGb: number;
  allowanceHours: number;
  rolloverHours: number;
  rows: DataCapRung[];
  binding: string | null;
  note: string;
  sources: { label: string; url: string }[];
}

// ---- The rate controller on a path that changes (DCI-308) ------------------

export interface RateController {
  thresholdUs: number;
  backoffPct: number;
  feedbackLagUs: number;
  lagFrames: number;
  dwellUs: number;
  dwellFrames: number;
  quietUs: number;
  marginPct: number;
  rateMaxBps: number;
  rateFloorBps: number;
  rateQuantumBps: number;
  boundPpm: number;
  stepPpm: number;
}

export interface ClimbPolicy {
  id: string;
  name: string;
  kind: "none" | "bound" | "ratio" | "jump";
  stepPct: number;
  quiet: boolean;
  dwellUs: number;
}

export interface RateControlResponse {
  fps: number;
  slackUs: number;
  controller: RateController;
  path: {
    capacityGoodBps: number;
    capacityBadBps: number;
    meanGoodS: number;
    meanBadS: number;
    jitterSigmaUs: number;
    feedbackLagUs: number;
    seconds: number;
  };
  twinToday: {
    reactionFrames: number;
    lateBeforeReacting: number;
    late: number;
    peakUs: number;
    equivalentLagFrames: number;
    equivalentLagUs: number;
    lateAtEquivalentLag: number;
  };
  onset: {
    thresholdUs: number;
    backoffPct: number;
    feedbackLagUs: number;
    lateRising: number;
    lateDraining: number;
    late: number;
    peakUs: number;
    newRateBps: number;
  }[];
  falseAlarms: {
    thresholdUs: number;
    gaussianPerSecond: number;
    exponentialPerSecond: number;
    exponentialThreeInARowPerSecond: number;
  }[];
  policies: ClimbPolicy[];
  climb: { policy: string; feedbackLagUs: number; late: number; meanRateBps: number; peakUs: number }[];
  recovery: { policy: string; late: number; meanRateBps: number; framesToTop: number | null }[];
  margins: {
    feedbackLagUs: number;
    lagFrames: number;
    dwellFrames: number;
    boundPpm: number;
    specBoundPpm: number;
    safeMargin: number;
  }[];
  sweeps: { rule: string; marginPct: number; cases: number; late: number; worst: number }[];
  frontier: {
    thresholdUs: number;
    backoffPct: number;
    marginPct: number;
    dwellUs: number;
    latePerMinute: number;
    meanRateBps: number;
    backoffs: number;
    pareto: boolean;
  }[];
  probe: {
    badSpellS: number;
    latePerProbe: number;
    weight: number;
    periodS: number;
    costPerSpell: number;
    climbCostPerSpell: number;
  };
  ladder: {
    frames: number;
    startRateBps: number;
    capacity: { frame: number; capacityBps: number }[];
    changes: { frame: number; rateBps: number; event: "start" | "backoff" | "step" }[];
    lateFrames: number[];
    late: number;
    meanRateBps: number;
    peakUs: number;
  };
  thresholdsUs: number[];
  backoffsPct: number[];
  lagsUs: number[];
  note: string;
  basis: string;
  sources: { label: string; url: string }[];
}
