import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Max with GB300 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "addressspace"
  | "cpumemory"
  | "gpumemory"
  | "cpu"
  | "c2c"
  | "gpu"
  | "pcie"
  | "storage"
  | "display"
  | "network"
  | "cooling"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface DeskRegion {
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

export interface DeskAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: DeskRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  flowPaths?: FlowPathData[];
  photo: Photo | null;
}

export type InferencePhase =
  | "off"
  | "power"
  | "post"
  | "boot"
  | "map"
  | "prefill"
  | "decode"
  | "sustained";

export interface InferenceState {
  step: number;
  phase: InferencePhase;
  label: string;
  description: string;
  activeRegions: string[];
  // What the supply delivers (DC); wallWatts is what the wall gives it.
  powerWatts: number;
  wallWatts: number;
  coherentMemoryGb: number;
  weightsHbmGb: number;
  weightsLpddrGb: number;
  explicitCopiesGb: number;
  storageReadGb: number;
  // Pinned alias in models.py: to_camel would produce "c2CGbps".
  c2cGbps: number;
  tokensPerSecond: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface InferenceResponse {
  trace: InferenceState[];
  viz?: Viz | null;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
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

// DCI-154: GET /api/placement, fill the HBM by bytes read per token
// (opt-in; the trace is unchanged).
export interface PlacementCase {
  id: string;
  label: string;
  contextTokens: number;
  kvCacheGb: number;
  kvInHbm: boolean;
  reserveGb: number;
  zipfS: number;
  hbmDenseGb: number;
  expertsInHbmGb: number;
  hbmKvGb: number;
  hbmFreeGb: number;
  lpddrExpertsGb: number;
  lpddrKvGb: number;
  hbmReadGbPerToken: number;
  lpddrReadGbPerToken: number;
  tokensPerSecond: number;
}

export interface PlacementResponse {
  id: string;
  title: string;
  zipfS: number;
  hbmGb: number;
  lpddrGb: number;
  denseGb: number;
  experts: number;
  expertsGb: number;
  kvMbPerToken: number;
  marginalExpertDensity: number;
  longContextTokens: number;
  cases: PlacementCase[];
  variants: PlacementCase[];
  estimates: string[];
  summary: string;
}

// TI-013: GET /api/circuits, supply output against what a circuit carries.
export interface CircuitCheck {
  id: string;
  label: string;
  volts: number;
  breakerAmps: number;
  breakerWatts: number;
  continuousWatts: number;
  wallWatts: number;
  amps: number;
  marginW: number;
  fits: boolean;
}

export interface CircuitResponse {
  title: string;
  efficiency: number;
  continuousFraction: number;
  loads: {
    id: string;
    label: string;
    dcWatts: number;
    wallWatts: number;
    circuits: CircuitCheck[];
  }[];
  summary: string;
  note: string;
}

// DCI-279: GET /api/load, where the map stage's 240 s comes from.
export interface LoadStage {
  phase: string;
  label: string;
  seconds: number;
  endsAtSeconds: number;
}

export interface LoadCase {
  id: string;
  loader: string;
  layout: string;
  dropAfterCopy: boolean;
  loaderLabel: string;
  layoutLabel: string;
  rateGbps: number;
  drivesGbps: number;
  loadSeconds: number;
  loadBoundBy: "loader" | "one-drive" | "four-drives";
  loadBoundLabel: string;
  lpddrPeakGb: number;
  lpddrMarginGb: number;
  fits: boolean;
  stages: LoadStage[];
  firstTokenSeconds: number;
  longestStage: string;
  longestLabel: string;
  longestSeconds: number;
  shorterThanBoot: boolean;
  shorterThanPost: boolean;
}

export interface LoadResponse {
  title: string;
  modelGb: number;
  poolGb: number;
  osReserveGb: number;
  drives: number;
  driveGbps: number;
  linkGbps: number;
  mmapGbps: number;
  parallelEfficiency: number;
  stagingSeconds: number;
  traceMapSeconds: number;
  defaultId: string;
  loaders: { id: string; label: string }[];
  layouts: { id: string; label: string }[];
  cases: LoadCase[];
  summary: string;
  memoryNote: string;
  estimates: string[];
  sourceLabel: string;
  sourceUrl: string;
}
