import type { Viz } from "@twinsim/twin-ui";
import type { FlowPathData } from "@twinsim/twin-ui";
// Wire types for the IR7000 + PowerCool visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "cdu"
  | "manifold"
  | "coldplate"
  | "airdoor"
  | "power"
  | "facility"
  | "sensor";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface RackRegion {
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

export interface RackAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: RackRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where coolant, power or data travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
}

export type ThermalPhase =
  | "off"
  | "fill"
  | "pump"
  | "verify"
  | "airdoor"
  | "load"
  | "balance"
  | "steady"
  | "leak"
  | "respond"
  | "isolate"
  | "degraded";

export interface ThermalState {
  step: number;
  phase: ThermalPhase;
  label: string;
  description: string;
  activeRegions: string[];
  itLoadWatts: number;
  liquidWatts: number;
  airWatts: number;
  flowLpm: number;
  // Computed by the backend from the heat and flow above; 0 with no heat.
  riseK: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Present only on the branch-leak trace (backend/app/models.py LeakState).
  storedWatts?: number;
  bayPlateC?: number;
  leakBay?: string | null;
  isolatedBays?: string[];
  coolantLostL?: number;
  tripSeconds?: number | null;
}

export interface Scenario {
  id: string;
  name: string;
  summary: string;
}

export type LeakOrder = "power-first" | "valve-first";

// The thermal page's own prose, resolved server-side at the reader's level.
export interface PageCopy {
  intro: string;
  hint: string;
  balanceNote: string;
  playbackNote: string;
}

export interface ThermalResponse {
  trace: ThermalState[];
  viz?: Viz | null;
  pageCopy?: PageCopy | null;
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

// --- The load-step page (DCI-248): backend/app/loadstep.py -------------------

export interface TransientSample {
  t: number;
  heatWatts: number;
  flowLpm: number;
  riseK: number;
  measuredRiseK: number;
}

export interface StepSummary {
  strategy: string;
  peakRiseK: number;
  peakAtS: number;
  secondsAboveLimit: number;
  settleSeconds: number | null;
  finalRiseK: number;
  headsForK: number;
  flowBeforeLpm: number;
  flowAfterLpm: number;
  pumpPowerOneIn: number;
}

export interface TransientResponse {
  strategy: string;
  case: string;
  telemetryDelayS: number;
  fromWatts: number;
  toWatts: number;
  setPointK: number;
  limitK: number;
  samples: TransientSample[];
  summary: StepSummary;
}

export interface LoopConstant {
  id: string;
  label: string;
  value: number;
  unit: string;
  origin: "twin" | "table" | "handbook" | "estimate";
  note: string;
}

export interface TuningRow {
  loadWatts: number;
  flowLpm: number;
  gainKPerLpm: number;
  tauS: number;
  pipeDeadS: number;
  deadS: number;
  lagPlusTauS: number;
  kcLpmPerK: number;
  tiS: number;
}

export interface SensitivityRow {
  id: string;
  label: string;
  capacityKjPerK: number;
  feedback: StepSummary;
  feedbackFull: StepSummary;
  feedforward: StepSummary;
}

export interface LoadStepResponse {
  pageCopy: {
    intro: string;
    caveat: string;
    strategies: { id: string; name: string; note: string }[];
  };
  cases: { id: string; name: string; fromWatts: number; toWatts: number }[];
  delaysS: number[];
  defaultDelayS: number;
  setPointK: number;
  limitK: number;
  constants: LoopConstant[];
  tuning: TuningRow[];
  comparison: StepSummary[];
  delaySweep: { delayS: number; summary: StepSummary }[];
  lightLoad: StepSummary[];
  sensitivity: SensitivityRow[];
  feedbackCrossings: number;
  feedbackFullCrossings: number;
  feedforwardCrossings: number;
  checks: {
    heldFlowHeadsForK: number;
    pipeDeadS: number;
    deadTimeGrowthLineK: number;
    deadTimeGrowthExactK: number;
    feedforwardLagBoundK: number;
    feedforwardNoDelayNoTrimOvershootK: number;
  };
}
