import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R6715 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "dimm"
  | "mem"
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
  // The twelve channels as pairs of slot region ids, and the processor's id.
  channels: { channel: string; slotIds: string[] }[];
  processorRegionId: string;
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PopulatePhase =
  | "empty"
  | "filling"
  | "onedpc"
  | "odd"
  | "doubling"
  | "twodpc"
  | "denser";

export interface PopulateState {
  step: number;
  phase: PopulatePhase;
  label: string;
  description: string;
  activeRegions: string[];
  dimmGb: number;
  dimmRank: string;
  dimmsInstalled: number;
  slots: number[];
  channelDimms: number[];
  channelsPopulated: number;
  channelsWithOne: number;
  channelsWithTwo: number;
  firstSlotsFilled: number;
  secondSlotsFilled: number;
  slotsEmpty: number;
  slotsTotal: number;
  capacityGb: number;
  busMts: number;
  bandwidthGbps: number;
  bandwidthPercentOfPeak: number;
  balanced: boolean;
  dellAllowed: boolean;
  cycleCost: number;
}

export interface KitRow {
  dimmGb: number;
  rank: string;
  oneDpcCapacityGb: number;
  oneDpcMts: number;
  oneDpcBandwidthGbps: number;
  twoDpcCapacityGb: number;
  twoDpcMts: number;
  twoDpcBandwidthGbps: number;
  bandwidthLossPercent: number;
  needsHighPerformanceFans: boolean;
}

export interface ContrastRow {
  id: string;
  machine: string;
  twinDirectory: string;
  twinPort: number;
  sockets: number;
  channels: number;
  how: string;
  capacityGb: number;
  mts: number;
  bandwidthGbps: number;
  basis: string;
  note: string;
}

export interface PopulateResponse {
  trace: PopulateState[];
  viz?: Viz | null;
  kits: KitRow[];
  contrastTargetGb: number;
  contrast: ContrastRow[];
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

export interface UpgradeOption {
  id: string;
  count: number;
  dimmGb: number;
  capacityGb: number;
  kept: number;
  bought: number;
  pulled: number;
  moved: number;
  busMts: number;
  bandwidthGbps: number;
  bandwidthChangePercent: number;
  needsHprFans: boolean;
  keptSlots: number[];
  movedSlots: number[];
  newSlots: number[];
}

export interface UpgradePlan {
  start: {
    count: number;
    dimmGb: number;
    capacityGb: number;
    busMts: number;
    bandwidthGbps: number;
    needsHprFans: boolean;
    slots: number[];
  };
  targetGb: number;
  options: UpgradeOption[];
  sentence: string;
  counts: number[];
  sizesGb: number[];
}

export interface UpgradeNotes {
  introTitle: string;
  intro: string;
  bandwidthNote: string;
  movingNote: string;
  readingNote: string;
}
