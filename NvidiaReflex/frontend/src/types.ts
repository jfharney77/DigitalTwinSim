import type { Viz } from "@twinsim/twin-ui";
// Wire types for the NVIDIA Reflex visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "peripheral"
  | "input"
  | "pacer"
  | "simulation"
  | "submission"
  | "driver"
  | "queue"
  | "gpu"
  | "warp"
  | "scanout"
  | "display"
  | "markers";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface StageRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which box the region belongs to: "peripheral", "pc" or "display". The
  // renderer outlines the PC from this field.
  zone: string;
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

export interface PipelineAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: StageRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type ClickPhase =
  | "idle"
  | "peripheral"
  | "sample"
  | "simulate"
  | "submit"
  | "driver"
  | "queue"
  | "render"
  | "scanout"
  | "photons"
  | "warp";

export interface ClickState {
  step: number;
  phase: ClickPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // What this stage adds, with Reflex on and (cf) off.
  stageMs: number;
  cfStageMs: number;
  // When the stage starts and ends, in ms since the click, on one clock.
  // Neighbouring stages may overlap.
  stageStartMs: number;
  stageEndMs: number;
  cfStageStartMs: number;
  cfStageEndMs: number;
  // How long the stage runs alongside the one before it.
  overlapMs: number;
  cfOverlapMs: number;
  // The click's age, read off the clock (the latest stage end so far).
  clickAgeMs: number;
  cfClickAgeMs: number;
  // The running sum of stage times: more than the age where stages overlap.
  stageSumMs: number;
  cfStageSumMs: number;
  // The hero counter and its counterfactual.
  msWaitingInRenderQueue: number;
  cfMsWaitingInRenderQueue: number;
  msBlockedByBackPressure: number;
  cfMsBlockedByBackPressure: number;
  pacerSleepMs: number;
  framesPerSecond: number;
  cfFramesPerSecond: number;
  frameWarpShipping: boolean;
  // null until the Frame Warp epilogue step.
  aimAgeMsWithFrameWarp: number | null;
  cycleCost: number;
}

export interface ModeRow {
  id: string;
  label: string;
  bottleneck: "gpu-bound" | "cpu-bound" | "display-bound";
  mode: "off" | "driver-ultra" | "reflex";
  // Clock span of the CPU side, and the (larger) sum of its stage times.
  cpuMs: number;
  cpuStageSumMs: number;
  gpuMs: number;
  framePeriodMs: number;
  framesPerSecond: number;
  backPressureMs: number;
  queueMs: number;
  pacerSleepMs: number;
  endToEndMs: number;
  stageSumMs: number;
  overlapMs: number;
  savedMs: number;
  basis: string;
  // Every stage's start and end under this setting, for the clock strip.
  spansMs: StageSpan[];
}

export interface StageSpan {
  stage: string;
  startMs: number;
  endMs: number;
  overlapMs: number;
}

export interface JitterPoint {
  marginMs: number;
  meanLatencyMs: number;
  p99LatencyMs: number;
  gpuIdlePct: number;
  closedFormIdlePct: number;
  idleFramePct: number;
}

export interface JitterStudy {
  sigmaCpuMs: number;
  sigmaGpuMs: number;
  sigmaMs: number;
  cpuMs: number;
  gpuMs: number;
  frames: number;
  seed: number;
  predictor: string;
  latencyWeight: number;
  best: JitterPoint;
  exactLatencyMs: number;
  offLatencyMs: number;
  points: JitterPoint[];
  quantiles: { idleFramePct: number; marginMs: number }[];
  summary: string;
  modelNote: string;
}

export interface CapRow {
  refreshHz: number;
  capFps: number;
  vsyncFps: number;
  reflexFps: number;
  framesGivenUp: number;
  waitRemovedMs: number;
  savedMs: number;
}

export interface CeilingStudy {
  refreshHz: number;
  refreshPeriodMs: number;
  capFps: number;
  capRule: string;
  rows: CapRow[];
  summary: string;
  modelNote: string;
  rangeNote: string;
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

export interface ClickResponse {
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
  // Present only on ?scenario=jitter.
  jitter?: JitterStudy;
  // Present only on ?scenario=refresh-ceiling.
  ceiling?: CeilingStudy;
  trace: ClickState[];
  viz?: Viz | null;
  // Click to photons as an interval on one clock, not a sum of stage times.
  endToEndMs: number;
  cfEndToEndMs: number;
  savedMs: number;
  stageSumMs: number;
  cfStageSumMs: number;
  modes: ModeRow[];
  // Leveled landing prose for the click page (backend/app/anatomy.py).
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

// GET /api/ledger: the click's ledger with a monitor and a mouse chosen
// (DCI-339, DCI-347). The trace at /api/click is not changed by either.
export interface MonitorRow {
  id: string;
  label: string;
  basis: string;
  note: string;
  refreshHz: number;
  vTotal: number;
  lineTimeUs: number;
  scanoutMs: number;
  endToEndMs: number;
  cfEndToEndMs: number;
  changeMs: number;
}

export interface LedgerStage {
  stage: string;
  ms: number;
  cfMs: number;
  startMs: number;
  endMs: number;
  cfStartMs: number;
  cfEndMs: number;
  changed: boolean;
}

export interface LedgerResponse {
  monitor: MonitorRow;
  monitors: MonitorRow[];
  mouseRateHz: number;
  defaultMouseRateHz: number;
  pollWaitMs: number;
  worstPollWaitMs: number;
  peripheralMs: number;
  stages: LedgerStage[];
  endToEndMs: number;
  cfEndToEndMs: number;
  savedMs: number;
  stageSumMs: number;
  changeMs: number;
  traceEndToEndMs: number;
  traceCfEndToEndMs: number;
  monitorSpreadMs: number;
  mouseSavedMs: number;
  aimAgeMsWithFrameWarp: number;
  summary: string;
  scanNote: string;
  mouseNote: string;
  modelNote: string;
}
