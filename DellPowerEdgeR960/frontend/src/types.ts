import type { Viz } from "@twinsim/twin-ui";
// Wire types for the R960 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "interconnect"
  | "pcie"
  | "management"
  | "power";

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

export type PlacementPhase =
  | "standby"
  | "post"
  | "train"
  | "boot"
  | "load"
  | "interleaved"
  | "reload"
  | "numa-aware"
  | "service"
  | "restored";

export type Policy = "none" | "interleaved" | "numa-aware";
export type Limiter = "none" | "channels" | "interconnect";

export interface PlacementState {
  step: number;
  phase: PlacementPhase;
  label: string;
  description: string;
  activeRegions: string[];
  policy: Policy;
  querying: boolean;
  socketsOnline: number;
  coresOnline: number;
  dimmsTrained: number;
  // The memory ledger, GB: used + free + notOnline = installed on every step.
  memoryInstalledGb: number;
  memoryOnlineGb: number;
  memoryUsedGb: number;
  memoryFreeGb: number;
  memoryNotOnlineGb: number;
  nodeUsedGb: number[];
  databaseGb: number;
  // The access ledger: local + remote = accesses; zero while no query runs.
  accessesPer10k: number;
  localPer10k: number;
  remotePer10k: number;
  latencyMultiple: number;
  bandwidthPerSocketGbs: number;
  bandwidthLimiter: Limiter;
  // Per thousand of one socket-to-socket path, and the traffic per socket at
  // which the paths are full; both 0 while no query runs.
  linkUtilPermille: number;
  linkCeilingGbs: number;
  cycleCost: number;
}

export interface Arithmetic {
  sockets: number;
  coresPerSocket: number;
  dimmSlots: number;
  dimmsPerSocket: number;
  channelsPerSocket: number;
  dimmsPerChannel: number;
  dimmGb: number;
  memoryTotalGb: number;
  memoryPerSocketGb: number;
  speedOnePerChannelMts: number;
  speedTwoPerChannelMts: number;
  peakGbsPerSocket: number;
  peakGbsSystem: number;
  peakGbsPerSocketOnePerChannel: number;
  upiLinksPerProcessorMax: number;
  remoteLatencyRatio: number;
  linkCapacityGbs: number;
  sharedPercent: number;
  databaseGb: number;
  interleavedLocalPercent: number;
  interleavedLatencyMultiple: number;
  interleavedBandwidthGbs: number;
  awareLocalPercent: number;
  awareLatencyMultiple: number;
  awareBandwidthGbs: number;
}

export interface PlacementResponse {
  trace: PlacementState[];
  viz?: Viz | null;
  arithmetic: Arithmetic | null;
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
