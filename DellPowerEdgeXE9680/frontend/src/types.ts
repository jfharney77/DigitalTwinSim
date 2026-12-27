import type { Viz } from "@twinsim/twin-ui";
// Wire types for the XE9680 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "gpu"
  | "nvswitch"
  | "compute"
  | "network"
  | "storage"
  | "cooling"
  | "power"
  | "management";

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

export type PowerOnPhase =
  | "off"
  | "power"
  | "post"
  | "gpuinit"
  | "fuse"
  | "fabric"
  | "ready";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  gpusInDomain: number;
  nicsUp: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface PowerOnResponse {
  trace: PowerOnState[];
  viz?: Viz | null;
  // Leveled landing prose for the Power-on page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
}

export interface PsuTable {
  wattsEach: number;
  rows: { live: number; usableWatts: number; feedLost: boolean }[];
  fullLoadWatts: number;
  nonGpuWattsEstimate: number;
  reducedGpuCapWatts: number;
  note: string;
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
