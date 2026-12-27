// Mirrors backend/app/models.py (camelCase over the wire), by hand.
import type { Viz } from "@twinsim/twin-ui";

export type RegionKind =
  | "soc" | "gpu" | "memory" | "storage" | "wireless" | "io" | "power" | "battery"
  | "display" | "cooling";

export type ChannelPhase =
  | "boxed" | "boot" | "enumerate" | "brand" | "render" | "upgrade" | "reboot"
  | "render2" | "done";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface BoardRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  photo?: Photo | null;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface LaptopAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: BoardRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo?: Photo | null;
}

export interface ChannelState {
  step: number;
  phase: ChannelPhase;
  label: string;
  description: string;
  activeRegions: string[];
  modules: number;
  moduleGb: number;
  moduleLayout: string;
  channels: number;
  memoryWidthBits: number;
  speedMts: number;
  peakGbps: number;
  maxGbps: number;
  bandwidthLeftOnTheTableGbps: number;
  graphicsBrand: string;
  peakGflops: number;
  ridgeFlopPerByte: number;
  workloadFlopPerByte: number;
  attainableGflops: number;
  bound: "memory" | "compute";
  rendering: boolean;
  scanoutGbps: number;
  scanoutShare: number;
  powered: boolean;
  elapsedSeconds: number;
  durationSeconds: number;
  cycleCost: number;
}

export interface RooflinePoint {
  flopPerByte: number;
  oneChannelGflops: number;
  twoChannelGflops: number;
}

export interface Roofline {
  points: RooflinePoint[];
  peakGflops: number;
  ridgeOne: number;
  ridgeTwo: number;
  workloadFlopPerByte: number;
  note: string;
}

export interface ChannelResponse {
  trace: ChannelState[];
  viz?: Viz | null;
  scenario: string;
  roofline: Roofline;
  introTitle: string;
  intro: string;
  estimateNote: string;
}

export interface Scenario {
  id: string;
  name: string;
  summary: string;
}

export interface LayoutRow {
  id: string;
  chassis: string;
  memoryType: string;
  layout: string;
  totalGb: number;
  speedMts: number;
  channels: number;
  peakGbps: number;
  graphicsBrand: string;
  ridgeFlopPerByte: number;
  attainableGflops: number;
  listedByDell: boolean;
  note: string;
}

export interface LayoutsResponse {
  lead: string;
  rows: LayoutRow[];
  workloadFlopPerByte: number;
  peakGflops: number;
  estimateNote: string;
  conflicts: string[];
  notRead: string[];
  findings: Stat[];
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
