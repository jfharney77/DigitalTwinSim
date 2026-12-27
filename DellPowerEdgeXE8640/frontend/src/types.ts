import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the XE8640 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "gpu"
  | "pump"
  | "radiator"
  | "fan"
  | "compute"
  | "memory"
  | "network"
  | "storage"
  | "power"
  | "management"
  | "external";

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
  flowPaths: FlowPathData[];
  overview: string;
  photo: Photo | null;
}

export type PowerOnPhase =
  | "off"
  | "power"
  | "cooling"
  | "post"
  | "gpu"
  | "load"
  | "steady"
  | "fault"
  | "shutdown";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  itWatts: number;
  gpuWatts: number;
  liquidLoopWatts: number;
  directAirWatts: number;
  airWatts: number;
  facilityWaterWatts: number;
  psuUsableWatts: number;
  psuHeadroomWatts: number;
  pumpsRunning: number;
  airflowCfm: number;
  airRiseAtSeaLevelFlowK: number;
  inletLimitC: number;
  altitudeM: number;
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

export interface PowerOnResponse {
  trace: PowerOnState[];
  viz?: Viz | null;
  // Leveled landing prose for the Power-on page (backend/app/anatomy.py).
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
