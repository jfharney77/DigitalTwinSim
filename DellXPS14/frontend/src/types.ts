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
}

export interface DayResponse {
  trace: DayState[];
  viz?: Viz | null;
  batteryWhFull: number;
  lightPackageCeilingWatts: number;
  // Leveled landing prose for the day page (backend/app/anatomy.py).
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
