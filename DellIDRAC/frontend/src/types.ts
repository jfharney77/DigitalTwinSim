import type { Viz } from "@twinsim/twin-ui";
// Wire types for the iDRAC9 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "soc"
  | "memory"
  | "network"
  | "sideband"
  | "io"
  | "power"
  | "security"
  | "sensor";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface Block {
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

export interface SubsystemMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: Block[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type BringUpPhase =
  | "off"
  | "standby"
  | "reset"
  | "bootldr"
  | "kernel"
  | "services"
  | "ready";

// The firmware-update failure scenario starts at "ready" and walks these.
export type UpdatePhase =
  | "upload"
  | "verify"
  | "stage"
  | "reboot"
  | "bootcheck"
  | "rollback"
  | "restored";

// The predictive-failure scenario: sixty days on a working host.
export type PredictPhase =
  | "baseline"
  | "fan-alert"
  | "fan-window"
  | "psu-watch"
  | "psu-alert"
  | "psu-window"
  | "renewed";

export type ScenarioId =
  | "bring-up"
  | "firmware-update-rollback"
  | "predictive-failure"
  | "memory-ce-history";

// The memory-ce-history scenario (DCI-058): weeks of correctable errors
// read into fault modes. Absent from every other trace.
export type MemPhase = "quiet" | "first-errors" | "patterns" | "widening" | "verdict";
export type MemAction = "keep" | "repair-row" | "replace";
export type FaultMode = "bit" | "row" | "column" | "bank" | "multibank";

export interface MemDevice {
  rank: number;
  device: number;
  events: number;
  /** Distinct banks, rows and columns among the events. */
  distinct: number[];
  posterior: Record<FaultMode, number>;
  dominant: FaultMode;
}

export interface MemRisk {
  growth: string;
  horizonYears: number;
  pUe: number;
  action: MemAction;
  reason: string;
}

export interface MemDimm {
  dimm: string;
  events: number;
  devices: MemDevice[];
  risks: MemRisk[];
  yearsToTheta: Record<string, number | null>;
}

export interface MemSnapshot {
  week: number;
  dimms: MemDimm[];
  mostErrors?: string;
}

export interface MemNumber {
  name: string;
  value: number;
  unit: string;
  source: string;
  estimated: boolean;
}

export interface MemModeRow {
  mode: FaultMode;
  spread: number;
  vsBit: number;
  pUe: Record<string, number>;
}

export interface MemFaultModel {
  theta: number;
  horizons: number[];
  growths: string[];
  defaultGrowth: string;
  defaultHorizon: number;
  ppr: boolean;
  modes: MemModeRow[];
  numbers: MemNumber[];
  basis: string;
}

export type PartStatus =
  | "healthy"
  | "alert"
  | "scheduled"
  | "replaced"
  | "failed"
  | "off";

export interface PartHealth {
  status: PartStatus;
  /** Fan: rpm. Supply: efficiency in percent. Absent when the host is off. */
  reading?: number;
  /** The fitted trend in the reading's units: [day, value] pairs. */
  trend?: [number, number][];
  projectedLimitDay?: number;
  daysToLimit?: number;
}

export interface HealthSnapshot {
  fan: PartHealth;
  psu: PartHealth;
  fanDutyPercent: number;
  aliveFans: number;
  airflowCfm: number;
  fanPowerWatts: number;
  hostDcWatts: number;
  wallAcWatts: number;
  exhaustCelsius: number;
  psuRippleMillivolts?: number;
  psuInternalCelsius?: number;
  alivePsus: number;
  hostPowered: boolean;
}

export interface PartPrognosis {
  label: string;
  unit: string;
  decimals: number;
  healthyValue: number;
  limitValue: number;
  limitLabel: string;
  warningValue?: number;
  warningLabel?: string;
  alertDay?: number;
  projectedDayAtAlert?: number;
  swapDay?: number;
  counterfactualFailureDay?: number;
  leadDays?: number;
}

export interface Prognosis {
  seed: number;
  days: number;
  windowDays: number;
  horizonDays: number;
  persistDays: number;
  fan: PartPrognosis;
  psu: PartPrognosis;
  counterfactualOutageDay?: number;
  basis: string;
}

export interface ScenarioInfo {
  id: ScenarioId;
  name: string;
  summary: string;
  phases: string[];
  heroLabel: string;
  basis: string;
  /** The paragraph under the trace page's heading, at the reading level. */
  intro?: string;
  sources: SourceLink[];
}

export interface BringUpState {
  step: number;
  phase: BringUpPhase | UpdatePhase | PredictPhase | MemPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  progressPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Failure-scenario fields: absent from the bring-up trace entirely.
  hostPowered?: boolean;
  activePartition?: "A" | "B";
  runningVersion?: string;
  writingPartition?: "A" | "B";
  signatureVerified?: boolean;
  bootableImages?: number;
  managementReachable?: boolean;
  managementOutageSeconds?: number;
  failedRegions?: string[];
  logEntry?: string;
  // Predictive-failure fields: absent from the other two traces.
  day?: number;
  health?: HealthSnapshot;
  counterfactual?: HealthSnapshot;
  // Memory-fault fields: absent from the other three traces.
  week?: number;
  memory?: MemSnapshot;
}

export interface BringUpResponse {
  trace: BringUpState[];
  prognosis?: Prognosis;
  memfault?: MemFaultModel;
  viz?: Viz | null;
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

// --- Power cap (TI-050), mirrors backend models.py ---------------------------

export interface PowerCapInputs {
  cap: number;
  load: number;
  servers: number;
  circuitW: number;
}

export interface PowerCapPart {
  id: string;
  name: string;
  watts: number;
  cappable: boolean;
}

export interface PowerCapResponse {
  request: PowerCapInputs & { level: number };
  server: {
    uncappedW: number;
    floorW: number;
    hardwareFloorW: number;
    deliveredW: number;
    capMet: boolean;
    performancePct: number;
    parts: PowerCapPart[];
  };
  rack: {
    budgetW: number;
    deliveredW: number;
    floorSumW: number;
    uncappedW: number;
    circuitW: number;
    budgetBelowFloor: boolean;
    budgetFitsCircuit: boolean;
    drawFitsCircuit: boolean;
    peakFitsCircuit: boolean;
    serversByCap: number;
    serversByDraw: number;
  };
  timeline: { second: number; watts: number; phase: string }[];
  intro: string;
  verdict: string;
  rackVerdict: string;
  breakerNote: string;
  timelineNote: string;
  license: string;
  basis: string;
  sources: { label: string; url: string }[];
}

// --- Telemetry streaming budget (DCI-284) ---

export interface TelemetryInput {
  id: string;
  label: string;
  value: number;
  unit: string;
  basis: string;
  note: string;
}

export interface TelemetryFloor {
  id: string;
  seconds: number;
  what: string;
  source: { label: string; url: string };
}

export interface TelemetryResponse {
  request: { interval: number; fleet: number; poll: number | null; level: number };
  budget: import("./telemetry").Budget;
  rows: import("./telemetry").Budget[];
  intervals: number[];
  fleets: number[];
  inputs: TelemetryInput[];
  floors: TelemetryFloor[];
  metricIdsListed: number;
  reportsListed: number;
  dailyModelIntervalS: number;
  intro: string;
  verdicts: { id: string; text: string }[];
  pollNote: string;
  dailyNote: string;
  license: string;
  basis: string;
  sources: { label: string; url: string }[];
}
