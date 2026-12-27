import type { Viz } from "@twinsim/twin-ui";
// Wire types for the rule-explorer twin. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "cpu"
  | "heatsink"
  | "dimm"
  | "cooling"
  | "storage"
  | "riser"
  | "boot"
  | "gpu"
  | "raid"
  | "network"
  | "management"
  | "power";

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

export type CoolingPhase =
  | "pick-cpu"
  | "thermal-config"
  | "ambient-class"
  | "power-on"
  | "load"
  | "steady";

export type VerdictKind =
  | "air"
  | "air-restricted"
  | "dlc-required"
  | "not-supported"
  | "not-listed";

export interface Finding {
  rule: string;
  verdict: "allows" | "blocks" | "refuses" | "note";
  text: string;
  source: string;
  quote: string;
  url: string;
  verified: boolean;
}

export interface Counter {
  label: string;
  value: string;
  hero: boolean;
}

// The parts of the build every rule-explorer page reads; the rest of the
// backend's build object is shown nowhere generic.
export interface Build {
  headline: string;
  refused: boolean;
  reason: string;
  findings: Finding[];
  [key: string]: unknown;
}

export interface TraceState {
  step: number;
  phase: string;
  label: string;
  description: string;
  activeRegions: string[];
  elapsedSeconds: number;
  counters: Counter[];
  cycleCost: number;
  [key: string]: unknown;
}

export interface TraceResponse {
  build: Build;
  trace: TraceState[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
}

export type BuildRequest = Record<string, string>;

export interface Choice {
  id: string;
  label: string;
}

export interface Field {
  id: string;
  label: string;
  choices: Choice[];
}

export interface Options {
  fields: Field[];
  defaults: Record<string, string>;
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
  build: BuildRequest | null;
}

export interface LeverRow {
  id: string;
  label: string;
  classId: string;
  limitC: number;
  itWatts: number;
  uaWPerK: number;
  hours: number | null;
}

export interface LeverHold {
  classId: string;
  limitC: number;
  uaWPerK: number | null;
  airflowLPerS: number | null;
  airflowCfm: number | null;
  message: string;
}

export interface LeverCurve {
  hours: number[];
  asBuiltC: number[];
  yoursC: number[];
}

export interface LeversResponse {
  refused: boolean;
  itWatts: number;
  uaWPerK: number;
  wallsUaWPerK: number;
  buildingC: number;
  rows: LeverRow[];
  holds: LeverHold[];
  bestIds: string[];
  swaps: string[];
  matchUaWPerK: number | null;
  matchAirflowLPerS: number | null;
  curve: LeverCurve | null;
  lead: string;
  buildingNote: string;
  securityNote: string;
  nodeNote: string;
  estimateNote: string;
}
