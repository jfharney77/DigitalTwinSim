import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R470 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "cpu"
  | "dimm"
  | "storage"
  | "cooling"
  | "riser"
  | "network"
  | "management"
  | "fan"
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

export type RulePhase = "default" | "two-cages" | "350w" | "ambient" | "gaps";

export interface Verdict {
  status: "supported" | "not_supported" | "unknown";
  rule: string;
  reason: string;
  table: string;
  limitW: number;
  headroomW: number;
  tdpW: number;
  conditions: string[];
}

export interface BuildRequest {
  cpu: string;
  cage: string;
  fan: string;
  heatsink: string;
  ambient: string;
  dimmGb: number;
  gpu: boolean;
  psus: number;
}

export interface Options {
  cpus: { id: string; label: string }[];
  cages: { id: string; label: string }[];
  dimmGb: number[];
}

export interface RuleState {
  step: number;
  phase: RulePhase;
  label: string;
  description: string;
  activeRegions: string[];
  cpu: string;
  cpuKind: string;
  cores: number;
  tdpW: number;
  cage: string;
  cageLabel: string;
  fan: string;
  heatsink: string;
  ambient: string;
  verdict: Verdict;
  illustrativeAllowedW: number;
  supported: number;
  headroomW: number;
  cycleCost: number;
}

export interface AirflowPoint {
  q: number;
  fanDp: number;
  systemDp: number;
}

export interface AirflowCurve {
  cage: string;
  label: string;
  k: number;
  crossingQ: number;
  allowedW: number;
  points: AirflowPoint[];
}

export interface CpuRow {
  model: string;
  kind: string;
  cores: number;
  tdpW: number;
  inTable: boolean;
  fans: Record<string, string>;
}

export interface RuleResponse {
  trace: RuleState[];
  viz?: Viz | null;
  airflow: AirflowCurve[];
  cpus: CpuRow[];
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
