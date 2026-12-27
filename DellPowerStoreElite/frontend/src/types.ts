import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerStore Elite visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "nvram"
  | "cpu"
  | "memory"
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

export type JoinPhase =
  | "steady"
  | "power"
  | "join"
  | "mesh"
  | "rebalance"
  | "cutover"
  | "repurpose"
  | "elite";

export interface JoinState {
  step: number;
  phase: JoinPhase;
  label: string;
  description: string;
  activeRegions: string[];
  iopsThousands: number;
  downtimeSeconds: number;
  generationsInCluster: number;
  effectiveTb: number;
  elapsedSeconds: number;
  // Percent of the estate's volumes resident on the Elite. Illustrative: a
  // constant copy rate on the trace's clock, not a measured migration.
  dataOnElitePct: number;
  // Percent of the estate's volumes served through the Elite's ports. Each
  // volume's host paths move with it, so it equals dataOnElitePct.
  servedByElitePct: number;
  cycleCost: number;
}

export interface JoinResponse {
  trace: JoinState[];
  viz?: Viz | null;
  // Only on ?scenario=paced-copy (DCI-314).
  scenario?: ScenarioInfo;
  pace?: PacedPlan;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  basis: string;
  sources: SourceLink[];
}

// The pace the paced-copy scenario runs at: the pace model's estimates.
export interface PacedPlan {
  copySharePct: number;
  capPct: number;
  floorPct: number;
  priorHostsIopsThousands: number;
  copyRateMbPerS: number;
  movedTb: number;
  reduction: number;
  copySeconds: number;
  copyHours: number;
  copyEndSeconds: number;
  defaultCopyHours: number;
  shiftSeconds: number;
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

// GET /api/pace (DCI-314): how fast the rebalance may copy under the service
// floor. An estimate served beside the trace; the trace does not read it.
export interface PaceRow {
  copySharePct: number;
  hostIopsThousands: number;
  hostSharePct: number;
  copyRateMbPerS: number;
  reducedHours: number;
  unreducedHours: number;
}

export interface PaceWindow {
  movedTb: number;
  needsRateMbPerS: number;
  needsSharePct: number;
  fits: boolean;
}

export interface PaceConstant {
  name: string;
  value: string;
  estimated: boolean;
  source: string;
  url: string | null;
}

export interface PaceResponse {
  title: string;
  intro: string;
  verdict: string;
  traceNote: string;
  modelNote: string;
  floorPct: number;
  capPct: number;
  baseIopsThousands: number;
  estateTb: number;
  reduction: number;
  reducedTb: number;
  windowSeconds: number;
  windowHours: number;
  windowReduced: PaceWindow;
  windowUnreduced: PaceWindow;
  rows: PaceRow[];
  constants: PaceConstant[];
}
