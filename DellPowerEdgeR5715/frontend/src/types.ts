import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R5715 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "controller"
  | "cpu"
  | "dimm"
  | "riser"
  | "nic"
  | "boot"
  | "power";

export type Phase = "idle" | "ingest" | "restore" | "verify" | "done";
export type Stage = "ingest" | "restore" | "verify";
export type Binding = "disks-sequential" | "disks-seek" | "network" | "processor";
export type ProcessorId = "9015" | "9135" | "9255" | "9335";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ServerRegion {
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

export interface ServerAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ServerRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export interface Build {
  processor: ProcessorId;
  stripKib: number;
  nicGbe: number;
  ports: number;
  verifyReaders: number;
}

export interface StageCpu {
  stage: Stage;
  busyCores: number;
  idleCores: number;
  busyPct: number;
}

export interface BackupClock {
  usableTb: number;
  storedTb: number;
  nightlyTb: number;
  restoreTb: number;
  networkMbs: number;
  disksSequentialMbs: number;
  ingestMbs: number;
  restoreMbs: number;
  verifyMbs: number;
  ingestMinutes: number;
  restoreHoursPerTb: number;
  verifyDays: number;
  binding: Record<Stage, Binding>;
  cores: number;
  cpu: StageCpu[];
  cpuBusyCores: number;
  cpuPeakCores: number;
  cpuBoundStages: number;
}

export interface BuildRow extends Build {
  ingestMinutes: number;
  restoreHoursPerTb: number;
  verifyDays: number;
  ingestBinding: Binding;
  restoreBinding: Binding;
  verifyBinding: Binding;
  cpuPeakCores: number;
  cpuBoundStages: number;
}

export interface ProcessorRow {
  id: ProcessorId;
  model: string;
  cores: number;
  tdpW: number;
  priceDeltaUsd: number;
  ingestMinutes: number;
  restoreHoursPerTb: number;
  verifyDays: number;
  cpuPeakCores: number;
  cpuIdleCoresAtPeak: number;
  cpuBoundStages: number;
}

export interface Measured {
  what: string;
  measured: string;
  model: string;
  note: string;
}

export interface BackupState {
  step: number;
  phase: Phase;
  label: string;
  description: string;
  activeRegions: string[];
  tbWritten: number;
  tbRead: number;
  elapsedHours: number;
  rateMbs: number;
  binding: Binding | null;
  cpuBusyCores: number;
  cpuIdleCores: number;
  cpuBoundStages: number;
  largestCpuElapsedHours: number;
  clock: BackupClock;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  basis: string;
  sources: SourceLink[];
}

export interface ContrastLink {
  twin: string;
  title: string;
  frontendPort: number;
  note: string;
}

export interface BackupResponse {
  scenario: ScenarioInfo;
  build: Build;
  trace: BackupState[];
  clock: BackupClock;
  processors: ProcessorRow[];
  measured: Measured[];
  estimates: string[];
  contrast: ContrastLink[];
  viz: Viz | null;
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
  scenario: string | null;
}
