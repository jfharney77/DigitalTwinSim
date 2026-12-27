import type { Viz } from "@twinsim/twin-ui";
// Wire types for the XE9712 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "gpu"
  | "compute"
  | "network"
  | "nvswitch"
  | "cooling"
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
}

export type PowerOnPhase =
  | "off"
  | "power"
  | "coolant"
  | "trayboot"
  | "gpuinit"
  | "fabric"
  | "fused"
  | "ready"
  // coolant-fault scenario only
  | "flowfault"
  | "isolate"
  | "repair"
  | "reverify"
  | "leak"
  | "traydown"
  | "held";

export type ScenarioId = "nominal" | "coolant-fault";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  gpusInDomain: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Cooling-interlock telemetry (additive).
  failedRegions: string[];
  branchesVerified: number;
  gpusPowered: number;
  gpuTempC: number;
}

export interface PowerOnResponse {
  trace: PowerOnState[];
  viz?: Viz | null;
  scenario: ScenarioId;
}

export type FeedFailure = "none" | "supply" | "shelf" | "feed";

export interface FeedResult {
  failure: FeedFailure;
  usableWatts: number;
  shortfallWatts: number;
  shedShare: number;
  lostFeed: "A" | "B" | null;
}

export interface FeedsResponse {
  loadWatts: number;
  shelfWatts: number;
  suppliesPerShelf: number;
  shelves: number;
  splitA: number;
  result: FeedResult;
  minimums: { failure: FeedFailure; shelves: number }[];
  grid: { shelves: number; splitA: number; results: FeedResult[] }[];
  intro: string;
  assumptions: string[];
  sources: { label: string; url: string }[];
}

export interface ScenarioInfo {
  id: ScenarioId;
  name: string;
  summary: string;
  hero: string;
  keyPhases: string[];
  sources: SourceLink[];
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
