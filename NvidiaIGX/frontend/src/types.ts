import type { Viz } from "@twinsim/twin-ui";
// Wire types for the NVIDIA IGX twin. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "sensor"
  | "ingest"
  | "network"
  | "cpu"
  | "gpu"
  | "memory"
  | "dgpu"
  | "display"
  | "fsi"
  | "smcu"
  | "safetyio"
  | "actuator"
  | "bmc"
  | "power";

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
  photo: Photo | null;
}

export type LinkKind = "frame" | "requires" | "monitors" | "manages";

// One edge of the dependency graph the hero counter is computed from.
export interface Link {
  source: string;
  target: string;
  kind: LinkKind;
  label: string;
}

export interface SafetyAction {
  id: string;
  label: string;
  trigger: string;
  path: string[];
  description: string;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface BoardAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: BoardRegion[];
  links: Link[];
  safetyActions: SafetyAction[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type FramePhase =
  | "idle"
  | "capture"
  | "ingest"
  | "preprocess"
  | "infer"
  | "render"
  | "display"
  | "hang"
  | "detect"
  | "stop"
  | "safe"
  // The safety-mcu-heartbeat-lost scenario's own phases.
  | "running"
  | "silent"
  | "lapse";

export interface FrameState {
  // Failure scenario only: the safety MCU and the run permit it refreshes.
  smcuAlive?: boolean;
  permitRefreshesMissed?: number;
  runPermitHeld?: boolean;
  step: number;
  phase: FramePhase;
  label: string;
  description: string;
  activeRegions: string[];
  // Regions that have stopped answering.
  hungRegions: string[];
  stageMs: number;
  // Running sum of the frame ledger for the frame in flight.
  glassToGlassMs: number;
  framesDisplayed: number;
  aiPathAlive: boolean;
  heartbeatsMissed: number;
  // Running sum of the stop ledger since the hang.
  stopLatencyMs: number;
  safeStopAsserted: boolean;
  machineMoving: boolean;
  // Set from the step where the drive acts on the stop: ms since the fault.
  torqueRemovedMs: number | null;
  standstillMs: number | null;
  coastMm: number | null;
  // Safety actions that need part of the AI stack. Exists to be zero.
  safetyActionsDependingOnAiStack: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface LedgerLine {
  id: string;
  label: string;
  ms: number;
  phase: FramePhase;
}

// backend/app/motion.py: what the machine does after the stop signal.
export interface MachineMotion {
  machine: {
    id: string;
    name: string;
    axis: string;
    stopType: string;
    speedMmS: number;
    decelMmS2: number;
    brakeDelayMs: number;
  };
  signalMs: number;
  torqueRemovedMs: number;
  standstillMs: number;
  stoppingMs: number;
  coastMm: number;
  curve: { ms: number; speedMmS: number }[];
}

export interface MachinesResponse {
  defaultId: string;
  machines: MachineMotion[];
  note: string;
  sources: SourceLink[];
}

export interface FrameResponse {
  motion?: MachineMotion | null;
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
  trace: FrameState[];
  viz?: Viz | null;
  frameLedger: LedgerLine[];
  stopLedger: LedgerLine[];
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

// One trace the twin can play, as GET /api/scenarios lists it.
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  whatFails: string;
  whatHolds: string;
  basis: string;
  sources: SourceLink[];
}

// GET /api/heartbeat (backend/app/heartbeat.py, DCI-149).
export interface HeartbeatEval {
  label: string;
  model: string;
  periodMs: number;
  beats: number;
  windowMs: number;
  detectBestMs: number;
  detectWorstMs: number;
  stopLatencyMs: number;
  standstillMs: number;
  distanceMm: number;
  falseStopsPerYear: number;
  beatsPerSecond: number;
}

export interface HeartbeatResponse {
  windowMode: string;
  model: string;
  targetPerYear: number;
  q: number;
  pauseRatePerS: number;
  pauseMeanMs: number;
  histogram: number[][];
  histogramHours: number;
  kMmPerS: number;
  stoppingMs: number;
  chosen: HeartbeatEval;
  today: HeartbeatEval;
  plan: HeartbeatEval[];
  stopLedger: LedgerLine[];
  stopMsByStep: number[];
  table: { label: string; periodsMs: number[]; pick: HeartbeatEval }[];
  note: string;
}

export interface HeartbeatInputs {
  windowMode: string;
  model: string;
  periodMs: number;
  beats: number;
  q: number;
  pauseRatePerS: number;
  pauseMeanMs: number;
  targetPerYear: number;
  histogram: string;
  histogramHours: number;
  stoppingMs: number;
}
