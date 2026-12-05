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
  // The running ledger.
  clickAgeMs: number;
  cfClickAgeMs: number;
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
  bottleneck: "gpu-bound" | "cpu-bound";
  mode: "off" | "driver-ultra" | "reflex";
  cpuMs: number;
  gpuMs: number;
  framePeriodMs: number;
  framesPerSecond: number;
  backPressureMs: number;
  queueMs: number;
  pacerSleepMs: number;
  endToEndMs: number;
  savedMs: number;
  basis: string;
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
  trace: ClickState[];
  viz?: Viz | null;
  endToEndMs: number;
  cfEndToEndMs: number;
  savedMs: number;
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
