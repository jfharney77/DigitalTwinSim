import type { Viz } from "@twinsim/twin-ui";
// Wire types for the NVIDIA A100 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind = "cores" | "accel" | "l2" | "gpumemory" | "nvlink" | "pcie";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ChipRegion {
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

export interface ChipAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ChipRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type MatmulPhase =
  | "fp32-code"
  | "cuda-cores"
  | "round-inputs"
  | "exact-products"
  | "fp32-sums"
  | "eight-times"
  | "who-decides";

export interface MatmulRequest {
  k: number;
  signs: string;
  n: number;
}

export interface Bits {
  value: number;
  fp32: string;
  tf32: string;
  dropped: string;
  exponent: number;
  changedBy: number;
}

export interface MatmulResult {
  request: MatmulRequest;
  outputs: number;
  productsChecked: number;
  productsExact: boolean;
  fp32Error: number;
  tf32Error: number;
  errorRatio: number;
  inputChangeMax: number;
  fp32Ms: number;
  tf32Ms: number;
  speedup: number;
  example: Bits;
}

export interface MatmulState {
  step: number;
  phase: MatmulPhase;
  label: string;
  description: string;
  activeRegions: string[];
  path: "fp32" | "tf32";
  result: MatmulResult;
  significandBits: number;
  peakTflops: number;
  errorPpm: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface MatmulResponse {
  trace: MatmulState[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
}

export interface Options {
  ks: number[];
  signs: string[];
  ns: number[];
  default: MatmulRequest;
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
  request: MatmulRequest | null;
}
