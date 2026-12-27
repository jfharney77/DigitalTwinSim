import type { Viz } from "@twinsim/twin-ui";
// Wire types for the DDR5 RDIMM visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind = "memory" | "ecc-memory" | "buffer" | "power" | "management" | "connector";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ModuleRegion {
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

export interface ModuleAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ModuleRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type BurstPhase =
  | "slot-power"
  | "pmic-rails"
  | "spd-hub"
  | "rcd-shared"
  | "one-burst"
  | "two-at-once"
  | "same-peak"
  | "ddr4-one-bus"
  | "ddr4-one-line"
  | "ddr4-peak"
  | "all-on-a"
  | "b-waits"
  | "interleaved";

export interface BurstState {
  step: number;
  phase: BurstPhase;
  label: string;
  description: string;
  activeRegions: string[];
  generation: "DDR5" | "DDR4";
  mts: number;
  boardVolts: number;
  dramVolts: number;
  railMadeOn: "module" | "board" | "none";
  channels: number;
  busBits: number;
  linesInFlight: number;
  channelsBusy: number;
  dataBytes: number;
  eccBytes: number;
  burstNs: number;
  peakGbs: number;
  deliveredGbs: number;
  cycleCost: number;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  basis: string;
}

export interface BurstResponse {
  scenario: ScenarioInfo;
  trace: BurstState[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
}

export interface ModuleRequest {
  mts: number;
  lines: number;
  shareOnA: number;
}

export interface ChannelLoad {
  id: "a" | "b";
  lines: number;
  dataBytes: number;
  eccBytes: number;
  busyNs: number;
}

export interface ModuleVerdict {
  request: ModuleRequest;
  burstNs: number;
  subchannelGbs: number;
  peakGbs: number;
  channels: ChannelLoad[];
  finishNs: number;
  deliveredGbs: number;
  ofPeak: number;
  ddr4Gbs: number;
  wideBusGbs: number;
  note: string;
}

export interface Options {
  speeds: number[];
  default: ModuleRequest;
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
  build: ModuleRequest | null;
}
