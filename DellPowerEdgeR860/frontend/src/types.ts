import type { Viz } from "@twinsim/twin-ui";
// Wire types for the R860 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "pcie"
  | "management"
  | "power"
  | "outlet";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface NodeRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which socket (1 to 4) the region belongs to; 0 for shared parts.
  socket: number;
  // Memory banks only: DIMM slots in the bank and the channels they sit on.
  slots: number;
  channels: number;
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

export interface NodeAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: NodeRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type FeedPhase =
  | "standby"
  | "post"
  | "light-build"
  | "light-pull"
  | "full-build"
  | "full-pull-high"
  | "low-line"
  | "full-pull-low"
  | "restored";

export type Line = "high" | "low";
export type BuildId = "light" | "full";
export type Tag = "source" | "estimate";

// Watts are DC watts at the supplies' outputs unless the name says wall.
export interface FeedState {
  step: number;
  phase: FeedPhase;
  label: string;
  description: string;
  activeRegions: string[];
  build: BuildId;
  supplyId: string;
  supplyLabel: string;
  line: Line;
  feedVolts: number;
  suppliesPresent: number;
  processorsOnline: number;
  dimmsInstalled: number;
  memoryGb: number;
  memorySpeedMts: number;
  // The whole build's planning watts, and how much of it is sourced.
  buildWatts: number;
  sourcedWatts: number;
  estimatedWatts: number;
  // carried + spare = offered, and carried + shortfall = demand, every step.
  demandWatts: number;
  singleSupplyWatts: number;
  offeredWatts: number;
  carriedWatts: number;
  spareWatts: number;
  shortfallWatts: number;
  perSupplyWatts: number;
  redundantAtThisVoltage: boolean;
  headroomWatts: number;
  survivorLoadPercent: number;
  // Estimates: the draw at the wall.
  efficiencyPercent: number;
  wallWatts: number;
  wallAmpsPerFeed: number;
  cycleCost: number;
}

export interface SupplyRow {
  id: string;
  label: string;
  grade: string;
  ratedWatts: number;
  voltageRange: string;
  voltageSource: string;
  highLineWatts: number;
  highLineSource: string;
  // null where Dell does not rate the supply for 100 to 120 V.
  lowLineWatts: number | null;
  lowLineSource: string;
  peakHighWatts: number;
  peakLowWatts: number | null;
  cord: string;
  cordSource: string;
}

export interface PartRow {
  id: string;
  label: string;
  qty: number;
  wattsEach: number;
  watts: number;
  tag: Tag;
  source: string;
}

export interface BuildRow {
  id: BuildId;
  label: string;
  summary: string;
  supplyId: string;
  parts: PartRow[];
  watts: number;
  sourcedWatts: number;
  estimatedWatts: number;
  processors: number;
  cores: number;
  dimms: number;
  dimmsPerChannel: number;
  memoryGb: number;
  memorySpeedMts: number;
}

export interface VerdictRow {
  build: BuildId;
  supplyId: string;
  line: Line;
  rated: boolean;
  singleSupplyWatts: number | null;
  redundant: boolean;
  headroomWatts: number | null;
  estimateScaleAtFlip: number | null;
  reason: string;
}

export interface ProcessorRow {
  id: string;
  cores: number;
  tdpWatts: number;
  fourWatts: number;
  leftAtLowLineWatts: number;
  lightPartsRedundantLow: boolean;
  inletLimitC: number;
  inletNote: string;
}

export interface Arithmetic {
  sockets: number;
  coresPerSocket: number;
  dimmSlots: number;
  dimmsPerSocket: number;
  channelsPerSocket: number;
  memoryTotalGb: number;
  speedOnePerChannelMts: number;
  speedTwoPerChannelMts: number;
  supplyBays: number;
  supplyBaysSource: string;
  fans: number;
  pcieSlots: number;
  highLineVolts: number;
  lowLineVolts: number;
  largestLowLineWatts: number;
  largestLowLineSupply: string;
  fullProcessorWatts: number;
  siblingSupplyBays: number;
}

export interface FeedResponse {
  trace: FeedState[];
  viz?: Viz | null;
  arithmetic: Arithmetic | null;
  supplies: SupplyRow[];
  builds: BuildRow[];
  matrix: VerdictRow[];
  processors: ProcessorRow[];
  notes: string[];
  // Leveled landing prose (backend/app/anatomy.py).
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
