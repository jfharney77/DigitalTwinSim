import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the XE8812 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "gpu"
  | "cpu"
  | "nvlink"
  | "network"
  | "coldplate"
  | "sensor"
  | "manifold"
  | "cdu"
  | "facility"
  | "power"
  | "management";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface RackRegion {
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

export interface RackAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: RackRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where coolant or air travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
}

export type PowerOnPhase =
  | "off"
  | "fill"
  | "verify"
  | "power"
  | "boot"
  | "gpuinit"
  | "fuse"
  | "fabric"
  | "load"
  | "steady"
  // The board-leak scenario only.
  | "leak"
  | "boardoff"
  | "service"
  | "reverify"
  | "rejoin";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  itWatts: number;
  liquidWatts: number;
  // Exists to be zero: there is no fan to move heat into air.
  airWatts: number;
  fansInstalled: number;
  flowLpm: number;
  coolantRiseC: number;
  // The rack boundary, not the trays': estimated heat reaching the room from
  // the power shelves, the busbar and the rack's warm surfaces, as a range,
  // and what the whole rack draws from the facility. Watts.
  roomWattsLow?: number;
  roomWattsHigh?: number;
  facilityWatts?: number;
  gpusInDomain: number;
  domainsFused: number;
  fabricUp: boolean;
  elapsedSeconds: number;
  cycleCost: number;
  // Sent by the failure scenario only.
  gpusAvailable?: number;
  failedRegions?: string[];
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
}

export interface Comparison {
  text: string;
  linkLabel: string;
  directory: string;
  port: number;
  hash: string;
}

export interface PowerOnResponse {
  trace: PowerOnState[];
  viz?: Viz | null;
  // Leveled landing prose for the Power-on page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  comparison?: Comparison;
  sources?: SourceLink[];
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
