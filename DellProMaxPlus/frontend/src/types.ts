import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Max Plus inference visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "host"
  | "memory"
  | "storage"
  | "link"
  | "npu"
  | "aimemory"
  | "thermal"
  | "power"
  | "runtime";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface DeviceRegion {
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

export interface DeviceAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: DeviceRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where the weights travel on the map (backend twinkit.flow).
  flowPaths?: FlowPathData[];
}

export type InferencePhase =
  | "off"
  | "compile"
  | "load"
  | "resident"
  | "prefill"
  | "decode"
  | "sustained"
  | "offline";

export interface InferenceState {
  step: number;
  phase: InferencePhase;
  label: string;
  description: string;
  activeRegions: string[];
  weightsResidentGb: number;
  linkGbps: number;
  tokensPerSecond: number;
  npuWatts: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface InferenceResponse {
  trace: InferenceState[];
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

// Context that fits beside the weights (backend/app/context.py).
export type CacheMode = "full" | "chunked";

export interface ContextBank {
  regionId: string;
  layers: number;
  globalLayers: number;
  weightsGb: number;
  kvGb: number;
  headroomGb: number;
  fits: boolean;
}

export interface ContextCase {
  contextTokens: number;
  cacheMode: CacheMode;
  kvBits: number;
  npu1Layers: number;
  kvGb: number;
  headroomLeftGb: number;
  fits: boolean;
  tokensPerSecond: number | null;
  banks: ContextBank[];
  message: string;
}

export interface ContextMode {
  cacheMode: CacheMode;
  kvBits: number;
  npu1Layers: number;
  maxTokens: number;
  maxTokensWithReserve: number;
  firstBankToFill: string | null;
  note: string;
}

export interface ContextResponse {
  title: string;
  intro: string;
  notes: string;
  contextLengths: number[];
  defaultTokens: number;
  defaultCacheMode: CacheMode;
  defaultKvBits: number;
  defaultNpu1Layers: number;
  npu1LayerChoices: number[];
  headroomGb: number;
  reserveGb: number;
  modes: ContextMode[];
  cases: ContextCase[];
  sources: SourceLink[];
}

// TI-015: size per weight against the card's memory.
export interface FitRow {
  bits: number;
  label: string;
  gb109: number;
  fits109: boolean;
  gb120: number;
  fits120: boolean;
  largestBillion: number;
  used: boolean;
}

export interface FitResponse {
  title: string;
  intro: string;
  verdict: string;
  notes: string;
  cardGb: number;
  reserveGb: number;
  cacheTokens: number;
  cacheGb: number;
  bitsUsed: number;
  rows: FitRow[];
  sources: { label: string; url: string }[];
}
