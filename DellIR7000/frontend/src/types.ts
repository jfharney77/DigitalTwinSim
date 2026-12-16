import type { Viz } from "@twinsim/twin-ui";
import type { FlowPathData } from "@twinsim/twin-ui";
// Wire types for the IR7000 + PowerCool visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "cdu"
  | "manifold"
  | "coldplate"
  | "airdoor"
  | "power"
  | "facility"
  | "sensor";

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
  // Where coolant, power or data travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
}

export type ThermalPhase =
  | "off"
  | "fill"
  | "pump"
  | "verify"
  | "airdoor"
  | "load"
  | "balance"
  | "steady"
  | "leak"
  | "respond"
  | "isolate"
  | "degraded";

export interface ThermalState {
  step: number;
  phase: ThermalPhase;
  label: string;
  description: string;
  activeRegions: string[];
  itLoadWatts: number;
  liquidWatts: number;
  airWatts: number;
  flowLpm: number;
  // Computed by the backend from the heat and flow above; 0 with no heat.
  riseK: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Present only on the branch-leak trace (backend/app/models.py LeakState).
  storedWatts?: number;
  bayPlateC?: number;
  leakBay?: string | null;
  isolatedBays?: string[];
  coolantLostL?: number;
  tripSeconds?: number | null;
}

export interface Scenario {
  id: string;
  name: string;
  summary: string;
}

export type LeakOrder = "power-first" | "valve-first";

// The thermal page's own prose, resolved server-side at the reader's level.
export interface PageCopy {
  intro: string;
  hint: string;
  balanceNote: string;
  playbackNote: string;
}

export interface ThermalResponse {
  trace: ThermalState[];
  viz?: Viz | null;
  pageCopy?: PageCopy | null;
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
