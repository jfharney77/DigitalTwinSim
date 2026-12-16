import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R7615 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind = "storage" | "cooling" | "cpu" | "dimm" | "riser" | "power";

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

export type AssemblePhase =
  | "default-build"
  | "memory-trains"
  | "upgrade-6400"
  | "per-core"
  | "gpu-chassis"
  | "gpu-fans"
  | "gpu-legal"
  | "gpu-third";

export interface BuildRequest {
  cpu: string;
  dimmMts: number;
  dimmGb: number;
  chassis: string;
  rear: boolean;
  riser: string;
  gpu: string;
  gpuCount: number;
  fans: string;
  heatsink: string;
}

export interface BuildVerdict {
  build: BuildRequest;
  cores: number;
  dimmLabelMts: number;
  dimmRunMts: number;
  channels: number;
  memoryGb: number;
  peakBandwidthGbs: number;
  labelBandwidthGbs: number;
  bandwidthLostToLabelGbs: number;
  perCoreGbs: number;
  legal: boolean;
  rule: string;
  ruleText: string;
  ruleSource: string;
  reason: string;
  cable: string;
}

export interface AssembleState {
  step: number;
  phase: AssemblePhase;
  label: string;
  description: string;
  activeRegions: string[];
  build: BuildRequest;
  cores: number;
  dimmLabelMts: number;
  dimmRunMts: number;
  peakBandwidthGbs: number;
  labelBandwidthGbs: number;
  bandwidthLostToLabelGbs: number;
  perCoreGbs: number;
  gpus: number;
  legal: boolean;
  rule: string;
  ruleText: string;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface AssembleResponse {
  trace: AssembleState[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
}

export type PopulationPhase =
  | "all-twelve"
  | "dimm-errors"
  | "mapped-out"
  | "run-or-pull"
  | "remove-failed"
  | "restored";

export interface PopulationState {
  step: number;
  phase: PopulationPhase;
  label: string;
  description: string;
  activeRegions: string[];
  dimmsFitted: number;
  channelsPopulated: number;
  memoryGb: number;
  dimmRunMts: number;
  // null: an unbalanced build, for which Dell publishes no figure.
  peakBandwidthGbs: number | null;
  healthyRemoved: number;
  failedDimm: string;
  ruleText: string;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  basis: string;
  sources: SourceLink[];
}

export interface PopulationResponse {
  scenario: ScenarioInfo;
  trace: PopulationState[];
  viz?: Viz | null;
}

export interface Option {
  id: string;
  label: string;
}

export interface Options {
  cpus: Option[];
  dimmMts: number[];
  dimmGb: number[];
  chassis: Option[];
  risers: Option[];
  gpus: Option[];
  fans: Option[];
  heatsinks: Option[];
  default: BuildRequest;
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
  build: BuildRequest | null;
}
