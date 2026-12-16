import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R770AP visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "dimm"
  | "cpu"
  | "riser"
  | "storage"
  | "boot"
  | "network"
  | "management"
  | "cooling"
  | "power";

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

export type PopulatePhase =
  | "off"
  | "populate"
  | "train"
  | "stream"
  | "scale"
  | "mrdimm-ghost";

export interface PopulateState {
  step: number;
  phase: PopulatePhase;
  label: string;
  description: string;
  activeRegions: string[];
  dimmGb: number;
  dimmsInstalled: number;
  slots: string[];
  channelsPopulated: number;
  channelsPopulatedPerSocket: number;
  dimmsPerChannel: number;
  slotsFilled: number;
  slotsEmpty: number;
  slotsTotal: number;
  capacityGb: number;
  busMts: number;
  peakGbpsPerSocket: number;
  peakGbpsSystem: number;
  gbpsPerCore: number;
  r770GbpsPerCore: number;
  gbpsPerCoreVsR770: number;
  coresActive: number;
  deliveredGbps: number;
  sustainedCeilingGbps: number;
  kneeCores: number;
  ridgeFlopPerByte: number;
  processorWatts: number;
  counterfactual: boolean;
  mrdimmPeakGbpsPerSocket: number;
  mrdimmGbpsPerCore: number;
  cycleCost: number;
}

export interface TableRow {
  id: string;
  machine: string;
  channels: number;
  mts: number;
  cores: number;
  peakGbps: number;
  gbpsPerCore: number;
  basis: "twin" | "sourced" | "counterfactual";
  note: string;
}

export interface EstimateRow {
  name: string;
  value: string;
  why: string;
}

export interface RoofLine {
  id: string;
  label: string;
  cores: number;
  channels: number;
  mts: number;
  clockGhz: number;
  flopPerCycle: number;
  peakGflops: number;
  sustainedGbps: number;
  ridgeFlopPerByte: number;
  basis: "twin" | "sourced" | "counterfactual";
}

export interface Roofline {
  title: string;
  text: string;
  estimateNote: string;
  triadFlopPerByte: number;
  eta: number;
  roofs: RoofLine[];
}

export interface PopulateResponse {
  trace: PopulateState[];
  viz?: Viz | null;
  table: TableRow[];
  estimates: EstimateRow[];
  introTitle: string;
  intro: string;
  roofline?: Roofline | null;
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
