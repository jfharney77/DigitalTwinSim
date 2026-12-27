import type { Viz } from "@twinsim/twin-ui";
import type { FlowPathData } from "@twinsim/twin-ui";
// Wire types for the SN6000 fabric visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "spine"
  | "leaf"
  | "endpoint"
  | "optics"
  | "telemetry"
  | "cooling"
  | "management";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface FabricRegion {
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

export interface FabricAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: FabricRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where coolant, power or data travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
}

export type FabricPhase =
  | "off"
  | "power"
  | "linktrain"
  | "topology"
  | "ready"
  | "collective"
  | "congestion"
  | "reroute"
  | "steady"
  // The gray-link failure scenario's own phases (backend/app/scenarios.py).
  | "degrade"
  | "blind"
  | "telemetry"
  | "steer"
  | "drain"
  | "replace"
  | "restored"
  // The pause-storm scenario's own phases.
  | "hang"
  | "fill"
  | "leafpause"
  | "spinepause"
  | "stopped"
  | "watchdog"
  | "isolated";

export interface PausedLink {
  link: string; // "<leaf id>:<spine or endpoint id>"
  pausedBy: string;
  hop: number;
}

export type LinkStatus = "up" | "admin-down" | "training";

export interface FabricState {
  step: number;
  phase: FabricPhase;
  label: string;
  description: string;
  activeRegions: string[];
  fabricTbps: number;
  peakLinkPercent: number;
  droppedPackets: number;
  elapsedSeconds: number;
  cycleCost: number;
  // What losslessness costs (illustrative). hotLink is "<leaf id>:<spine id>",
  // set only while that link is saturated.
  hotLink: string | null;
  ecnMarkedPercent: number;
  pfcPausesPerSec: number;
  // Failure-scenario fields; all at their nothing-is-wrong defaults on the
  // healthy trace. sickLink is "<leaf id>:<spine id>".
  sickLink: string | null;
  sickLinkStatus: LinkStatus | null;
  sickLinkLocated: boolean;
  trafficSteered: boolean;
  // DCI-033: computed from the sick link's SNR margin (twinkit.linkphy).
  symbolErrorsPerSec: number;
  linkMarginDb: number | null;
  uncorrectableCodewordsPerSec: number;
  // Codewords per second by corrected symbols, bins 0..15, then 16 = failed.
  fecHistogramPerSec: number[];
  linkState: "healthy" | "watch" | "drain" | null;
  retransmitsPerSec: number;
  collectiveMs: number;
  // Pause-storm fields; left off the wire at their defaults.
  pausedLinks?: PausedLink[];
  victimEndpoints?: string[];
  watchdogDropped?: number;
  linksUp?: number | null;
  isolatedPort?: string | null;
  sinceHangMs?: number | null;
}

export interface FabricResponse {
  trace: FabricState[];
  viz?: Viz | null;
  scenario: string;
}

export interface Scenario {
  id: string;
  name: string;
  summary: string;
  heroField: string | null;
  heroLabel: string | null;
  // Leveled page prose that belongs to the scenario.
  intro: string;
  telemetryNote: string;
  playbackHint: string;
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

// --- Per-link loads (DCI-291): GET /api/linkloads ---------------------------

export interface DemandPart {
  spine: string;
  percent: number;
}

export interface DemandSplit {
  leaf: string;
  parts: DemandPart[];
  totalPercent: number;
}

export interface LinkLoadStep {
  step: number;
  phase: string;
  linkLoadPercent: Record<string, number>;
  pfcPausedLinks: string[];
  demand: DemandSplit | null;
  totalTbps: number;
  note: string;
}

export interface LinkLoadsResponse {
  bundleTbps: number;
  bundleNote: string;
  demandLeaf: string;
  steps: LinkLoadStep[];
}

// --- The reorder wait (DCI-293): GET /api/spray ------------------------------

export type SprayPolicy = "gbn" | "sr";
export type SprayTimeout = "none" | "auto" | "fixed" | "custom";

export interface SprayCase {
  policy: SprayPolicy;
  timeout: SprayTimeout;
  windowMax: number;
  pauseUs: number;
  timeoutUs: number;
  goodput: number;
  spuriousRetxPerSec: number | null;
  goodputAll: number;
  fabricTbps: number;
  collectiveMs: number;
  windowNeeded: number | null;
  bitmapBytes: number | null;
  bandwidthUs: number;
  recoveryUs: number;
  dominant: "bandwidth" | "recovery" | "neither";
}

export interface GoodputPoint {
  timeoutUs: number;
  gbn: number;
  sr244: number;
  sr512: number;
  sr1024: number;
}

export interface SkewRow {
  pauseUs: number;
  looseUs: number;
  strictUs: number;
}

export interface SprayStep {
  step: number;
  phase: string;
  sprayed: boolean;
  reason: string;
  slowLink: string | null;
  fastLink: string | null;
  slowLoadPercent: number | null;
  fastLoadPercent: number | null;
  pauseRateHz: number;
  lossRatio: number;
  tailPrefactor: number | null;
  tailMeanUs: number | null;
  skew: SkewRow[];
  heavyStrictUs: number | null;
  bestTimeoutGbnUs: number | null;
  bestTimeoutSrUs: number | null;
  cases: SprayCase[];
  custom: SprayCase | null;
  curve: GoodputPoint[];
}

export interface SprayResponse {
  scenario: string;
  frameNs: number;
  rttUs: number;
  windowFrames: number;
  maxPauseUs: number;
  messageFrames: number;
  fixedTimeoutUs: SkewRow[];
  policies: string[];
  timeouts: string[];
  windowCaps: number[];
  pausesUs: number[];
  intro: string;
  estimateNote: string;
  steps: SprayStep[];
  sources: SourceLink[];
}

// The gray link, seen coming (DCI-033's prediction): GET /api/linkforecast.
export interface ForecastDay {
  day: number;
  marginDb: number;
  slopeDbPerDay: number;
  daysToDrain: number | null;
  daysToGray: number | null;
  state: "healthy" | "watch" | "drain";
  correctedPerSec: number;
  tailBin: number;
  uncorrectablePerSec: number;
  retransmitsPerSec: number;
}

export interface LaneClassRow {
  id: string;
  label: string;
  lanes: number;
  lineRateGbps: number;
  symbolRateGbd: number;
  thresholdBer: number;
  snrThresholdDb: number;
  correctedPerSec: number;
  cliffTopDb: number;
  cliffBottomDb: number;
  grayLineBer: number;
  inUse: boolean;
  note: string;
}

export interface LinkForecastResponse {
  lane: string;
  lanes: number;
  startMarginDb: number;
  driftDbPerDay: number;
  swingDb: number;
  fitDays: number;
  watchDb: number;
  drainDb: number;
  grayDb: number;
  horizonDays: number;
  intro: string;
  note: string;
  days: ForecastDay[];
  laneClasses: LaneClassRow[];
  sources: SourceLink[];
}
