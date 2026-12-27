import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R760 visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "power"
  | "expansion"
  | "management"
  | "board";

// One part outlined on a photo: polygon vertices in 0–1 photo coordinates.
export interface PhotoHotspot {
  regionId: string;
  points: [number, number][];
}

export interface Photo {
  url: string;
  caption: string;
  credit: string; // ALWAYS rendered by the UI
  hotspots?: PhotoHotspot[] | null;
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
  // Optional depth for the isometric view, in map units.
  z?: number | null;
  height?: number | null;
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
  | "shutdown"
  | "off"
  | "standby"
  | "bmc"
  | "poweron"
  | "post"
  | "boot"
  | "os";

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
}

export interface PowerOnResponse {
  intro: string;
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
  basis: string;
  sources: SourceLink[];
}

export interface StageTotal {
  id: string;
  label: string;
  seconds: number;
  share: number;
}

export interface RebootPath {
  id: string;
  name: string;
  outOfServiceSeconds: number;
  stages: StageTotal[];
}

export interface RebootComparison {
  note: string;
  paths: RebootPath[];
}
