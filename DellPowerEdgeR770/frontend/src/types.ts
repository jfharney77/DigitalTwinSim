import type { Viz } from "@twinsim/twin-ui";
// Wire types for the R770 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "hpm"
  | "connector"
  | "scm"
  | "network"
  | "boot"
  | "riser"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface NodeRegion {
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

export interface NodeAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: NodeRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PowerOnPhase =
  | "off"
  | "standby"
  | "scm"
  | "verify"
  | "inventory"
  | "poweron"
  | "post"
  | "boot"
  | "os";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // The power ledger by module; the three terms sum to powerWatts.
  scmWatts: number;
  hostWatts: number;
  peripheralWatts: number;
  powerWatts: number;
  firmwareVerified: boolean;
  // Host draw while its firmware is unverified. Exists to be zero.
  unverifiedHostWatts: number;
  modulesIdentified: number;
  fanPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
}

// Memory training time per build (GET /api/training). Estimates.
export interface TrainingCase {
  dimms: number;
  ranksPerDimm: number;
  ranksPerChannel: number;
  fullSeconds: number;
  savedSeconds: number;
}

export interface TrainingResponse {
  basis: "estimate";
  note: string;
  defaultDimms: number;
  defaultRanks: number;
  rebootsPerYear: number;
  cases: TrainingCase[];
}

export interface PowerOnResponse {
  trace: TraceState[];
  viz?: Viz | null;
  // Leveled landing prose for the Power-on page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
}

// Repair traces (?scenario=): a failed board is swapped.
export type RepairPhase =
  | "fault"
  | "standby-only"
  | "pull"
  | "fit"
  | "scm"
  | "verify"
  | "inventory"
  | "restore"
  | "os";

export type StaysWith = "server" | "restored" | "old-board" | "unknown";

export interface Carried {
  item: string;
  staysWith: StaysWith;
  basis: "sourced" | "unknown";
  note: string;
  source: string | null;
  sourceLabel: string | null;
}

export interface RepairState extends Omit<PowerOnState, "phase"> {
  phase: RepairPhase;
  acPresent: boolean;
  failedRegions: string[];
  removedRegions: string[];
  fittedRegions: string[];
  carried: Carried[];
}

// The trace page plays either; only a repair step has the repair fields.
export type TraceState = (PowerOnState | RepairState) & Partial<Omit<RepairState, keyof PowerOnState>>;

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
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
