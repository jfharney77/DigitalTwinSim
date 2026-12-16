import type { Viz } from "@twinsim/twin-ui";
// Wire types for the XPS 14 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "pcore"
  | "ecore"
  | "ring"
  | "lpcore"
  | "cache"
  | "npu"
  | "media"
  | "gpu"
  | "io"
  | "memory"
  | "display"
  | "battery"
  | "power"
  | "cooling";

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
  // The silicon tile the region belongs to ("board" for everything else);
  // the renderer outlines each tile from this field.
  tile: string;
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

export interface LaptopAnatomy {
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

export type DayPhase =
  | "lid"
  | "boot"
  | "idle"
  | "call"
  | "burst"
  | "settle"
  | "standby";

export type Cluster = "none" | "lp-island" | "e-cores" | "p-cores";

export interface DayState {
  step: number;
  phase: DayPhase;
  label: string;
  description: string;
  activeRegions: string[];
  pCoresAwake: number;
  eCoresAwake: number;
  lpCoresAwake: number;
  foregroundCluster: Cluster;
  packageWatts: number;
  platformWatts: number;
  systemWatts: number;
  batteryWhRemaining: number;
  hoursRemaining: number;
  elapsedSeconds: number;
  durationSeconds: number;
  cycleCost: number;
  // Only on the hot-bag night's stretches.
  deepIdleSharePct?: number;
}

// The hot-bag night (backend/app/night.py).
export interface NightLine {
  id: string;
  label: string;
  note: string;
  points: { tHours: number; wh: number }[];
  whLeft: number;
  whSpent: number;
  stoppedAfterSeconds: number | null;
  stoppedBecause: "flat" | "hibernate" | null;
}

export interface NightSummary {
  scenario: string;
  title: string;
  summary: string;
  deepIdleSharePct: number;
  nightSeconds: number;
  awakeWatts: number;
  dripsWatts: number;
  whAtLidClose: number;
  breakevenAwakeSharePct: number | null;
  guardBudgetWh: number;
  guardBudgetPercent: number;
  lines: NightLine[];
  thisNight: NightLine;
  counterfactuals: NightLine[];
  assumptions: string[];
  sources: { label: string; url: string }[];
}

export interface DayResponse {
  trace: DayState[];
  viz?: Viz | null;
  batteryWhFull: number;
  lightPackageCeilingWatts: number;
  // Leveled landing prose for the day page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  night?: NightSummary;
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

// The second machine and the claim ledger (backend/app/{machines,claims}.py).
export type MachineId = "xps14" | "xps13";

export interface Sourced {
  label: string;
  url: string;
}

export interface MachineInfo {
  id: MachineId;
  name: string;
  model: string;
  batteryWh: number;
  claimHours: number;
  claimWatts: number;
  pCores: number;
  eCores: number;
  lpCores: number;
  facts: { label: string; value: string; source: Sourced }[];
  ports: { processor: string; ports: string; source: Sourced }[];
  absentRegions: string[];
  regionLabels: Record<string, string>;
}

export interface ClaimsResponse {
  machines: {
    id: MachineId;
    name: string;
    batteryWh: number;
    claimHours: number;
    claimNits: number;
    drawWatts: number;
    conditions: string;
    source: Sourced;
  }[];
  gapWatts: number;
  drawRatio: number;
  xps13HoursAtXps14Draw: number;
  xps14HoursAtXps13Draw: number;
  rows: {
    id: string;
    label: string;
    watts: number;
    basis: "arithmetic" | "estimate" | "unexplained";
    note: string;
  }[];
  panelCoefficientNote: string;
  conflicts: string[];
  processors: { name: string; cores: string; power: string; other: string; source: Sourced }[];
}
