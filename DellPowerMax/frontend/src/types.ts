import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerMax visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "vault"
  | "cache"
  | "cpu"
  | "fabric"
  | "io"
  | "power"
  | "cooling"
  | "battery"
  | "management"
  | "board";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ChassisRegion {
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

export interface ChassisAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ChassisRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PowerPhase =
  | "off"
  | "power"
  | "vault"
  | "boot"
  | "fabric"
  | "drives"
  | "pool"
  | "services"
  | "online";

export interface PowerOnState {
  step: number;
  phase: PowerPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  fanPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Present only on the SPS self-test step under ?scenario=battery-aging.
  spsRuntimeS?: number;
  spsStrandedSoc?: number;
  writePendingLimitGb?: number;
}

export interface PowerOnResponse {
  trace: PowerOnState[];
  // Optional drawing declarations (backend/app/viz.py).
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

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
}

export interface SweepRow {
  ageYears: number;
  cabinetC: number;
  runtimeS: number;
  strandedSoc: number;
  limitGb: number;
  stopReason: string;
  naiveRuntimeS: number;
  naiveLimitGb: number;
}

export interface SpsStudy {
  intro: string;
  caveat: string;
  limitNote: string;
  mirrorNote: string;
  replaceNote: string;
  assumptions: Stat[];
  dellStates: string[];
  sweep: SweepRow[];
  replaceBy: { limitGb: number; cabinetC: number; years: number | null }[];
  singleFlushProbability: number;
  singleFlushProbabilityOtherConvention: number;
  pairLoss: { rho: number; probability: number }[];
  dumpAllRuntimeS: number;
  sources: SourceLink[];
}

export type MetroArrayState = "serving" | "stopped" | "destroyed";

export interface MetroStep {
  step: number;
  label: string;
  description: string;
  ruling: string;
  preferred: MetroArrayState;
  other: MetroArrayState;
  preferredServing: boolean;
  otherServing: boolean;
  link: "up" | "cut" | "lost";
  writesAcked: number;
  writesOnlyOnPreferred: number;
  writesOnlyOnOther: number;
  ackedWritesDivergent: number;
  rpoWritesLost: number;
  service: "up" | "stopped";
}

export interface MetroStudy {
  failure: string;
  arbiter: string;
  failures: { id: string; name: string }[];
  arbiters: { id: string; name: string }[];
  intro: string;
  steps: MetroStep[];
  counterfactual: MetroStep[];
  counterfactualNote: string;
  outcomes: {
    failure: string;
    arbiter: string;
    preferred: MetroArrayState;
    other: MetroArrayState;
    service: "up" | "stopped";
  }[];
  countersNote: string;
  witnessNote: string;
  leftOut: string[];
  sources: SourceLink[];
}
