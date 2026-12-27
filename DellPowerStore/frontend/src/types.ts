import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerStore visualizer. These mirror the pydantic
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

// A service view redrawn for this repo from a vendor manual's figure. Never
// the vendor's own artwork; `credit` says so and is always rendered.
export interface LineArt {
  id: string;
  label: string;
  url: string;
  caption: string;
  credit: string;
  sourceLabel: string;
  sourceUrl: string;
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
  lineArt?: LineArt[];
}

export type PowerPhase =
  | "off"
  | "power"
  | "boot"
  | "drives"
  | "cluster"
  | "services"
  | "online";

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

// Failure scenarios extend the state additively: a power-on state carries
// none of these, a failover state carries all of them.
export type FailoverPhase =
  | "online"
  | "fault"
  | "failover"
  | "degraded"
  | "rejoin"
  | "resync"
  | "rebalance"
  | "restored";

export interface FailoverFields {
  failedRegions: string[];
  ackedWritesLost: number;
  ioPercent: number;
  nodesServing: number;
  nodeBLoadPercent: number;
  optimizedPathsPercent: number;
  writesMirrored: boolean;
  nodeAJoined: boolean;
}

export type TraceState = Omit<PowerOnState, "phase"> & {
  phase: PowerPhase | FailoverPhase;
} & Partial<FailoverFields>;

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  basis: string;
  sources: SourceLink[];
}

export interface PowerOnResponse {
  trace: TraceState[];
  viz?: Viz | null;
  // Present on failure scenarios only.
  scenario?: ScenarioInfo;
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

// --- write-burst lab (backend/app/writeburst.py) ---

export interface BurstConstant {
  id: string;
  label: string;
  value: number;
  unit: string;
  basis: "estimate" | "sourced";
  reasoning: string;
}

export interface BurstDataType {
  id: string;
  name: string;
  drr: number;
  note: string;
}

export interface BurstSeries {
  timesS: number[];
  cacheGb: number[];
  hostRate: number[];
}

// Rates are logical GB/s; a null time means "never".
export interface BurstCase {
  dataId: string;
  nodes: number;
  drr: number;
  destageRate: number;
  limitedBy: "drives" | "reduction";
  fills: boolean;
  timeToHighWaterS: number | null;
  tauS: number | null;
  freeBurstS: number | null;
  hostRateAfter: number;
  drainFromFullS: number | null;
  peakCacheGb: number;
  drainS: number;
  offeredGb: number;
  acknowledgedGb: number;
  acknowledgedHardWallGb: number;
  averageRate: number;
  shortfallPercent: number;
  verdict: string;
  series: BurstSeries;
}

export interface WriteBurstResponse {
  title: string;
  explain: string[];
  caveat: string;
  constants: BurstConstant[];
  dataTypes: BurstDataType[];
  rates: number[];
  lengths: number[];
  rate: number;
  lengthS: number;
  cacheGb: number;
  highWaterGb: number;
  horizonS: number;
  cases: BurstCase[];
  sources: SourceLink[];
}

// The drive failure tolerance planner (backend/app/resiliency.py).
export interface ResiliencyChoice {
  tolerance: number;
  data: number;
  parity: number;
  width: string;
  spareDrives: number;
  parityEfficiency: number;
  usableShare: number;
  usableDrives: number;
}

export interface ResiliencyRow {
  drives: number;
  single: ResiliencyChoice;
  double: ResiliencyChoice | null;
  secondFailureCostDrives: number | null;
}

export interface ResiliencyRule {
  tolerance: number;
  minDrives: number;
  width: string;
  basis: string;
}

export interface ResiliencyResponse {
  title: string;
  explain: string[];
  note: string;
  excluded: string;
  disagreement: string;
  drives: number;
  tolerance: number;
  selected: ResiliencyChoice;
  rows: ResiliencyRow[];
  minDrivesSingle: number;
  minDrivesDouble: number;
  maxDrives: number;
  rules: ResiliencyRule[];
  sources: SourceLink[];
}
