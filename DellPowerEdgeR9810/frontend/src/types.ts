import type { Viz } from "@twinsim/twin-ui";
// Wire types for the R9810 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "riser"
  | "network"
  | "boot"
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
  | "off"
  | "standby"
  | "poweron"
  | "train"
  | "enumerate"
  | "topology"
  | "boot"
  | "place"
  | "run"
  | "steady";

export interface PlacementState {
  step: number;
  phase: PlacementPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // This machine.
  socketsOnline: number;
  interSocketLinks: number;
  channelsTrained: number;
  memoryGbOnline: number;
  numaNodes: number;
  coresOnline: number;
  threadsPlaced: number;
  memoryAllocatedGb: number;
  // Millions of memory accesses per second (illustrative workload).
  memoryAccessesM: number;
  // Accesses whose thread and page are on different sockets. Exists to be zero.
  crossSocketAccessesM: number;
  // The same workload through the same model on two sockets.
  cfSockets: number;
  cfInterSocketLinks: number;
  cfNumaNodes: number;
  cfCrossSocketAccessesM: number;
  cfCrossSocketPercent: number;
  powerWatts: number;
  fanPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface PlacementResponse {
  trace: PlacementState[];
  viz?: Viz | null;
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

// --- sub-NUMA clustering (GET /api/snc, DCI-219) ---------------------------

export type SncModeId = "off" | "snc2" | "snc4";

export interface SncState {
  step: number;
  phase: PlacementPhase;
  numaNodes: number;
  domainUsedGb: number[];
  memoryAccessesM: number;
  crossSocketAccessesM: number;
  // Null with SNC off: there is only one domain to be in.
  crossDomainAccessesM: number | null;
  crossDomainPercent: number | null;
  meanLatencyMultiple: number | null;
  sncOffLatencyMultiple: number | null;
}

export interface SncWhatIf {
  farRatioPercents: number[];
  migratedPercents: number[];
  meanLatency: number[][];
  sncOffLatency: number[];
  crossDomainPercent: number[];
}

export interface SncMode {
  id: SncModeId;
  label: string;
  domains: number;
  coresPerDomain: number;
  channelsPerDomain: number;
  memoryPerDomainGb: number;
  threadsPerDomain: number;
  bandwidthPerDomainGbs: number;
  totalBandwidthGbs: number;
  breakEvenPercent: number | null;
  capacityWarning: string;
  trace: SncState[];
  whatIf: SncWhatIf | null;
}

export interface SncResponse {
  modes: SncMode[];
  farRatioPercent: number;
  migratedPercent: number;
  note: string;
}

// --- what the zero is worth (GET /api/yardstick, TI-115) -------------------

export interface YardstickPreset {
  id: string;
  label: string;
  sharedPercent: number;
  summary: string;
}

export interface YardstickResponse {
  sharedPercents: number[];
  migratedPercents: number[];
  // Both grids are [migrated share][shared share].
  oneSocketPercent: number[][];
  twoSocketPercent: number[][];
  defaultSharedPercent: number;
  defaultMigratedPercent: number;
  presets: YardstickPreset[];
  pinning: string;
  note: string;
}

// --- bandwidth per core and loaded latency (GET /api/bandwidth, DCI-385) ----

export interface BandwidthMachine {
  id: "r9810" | "r770";
  label: string;
  status: "announced" | "shipping";
  sockets: number;
  channels: number;
  mts: number;
  cores: number;
  peakGbs: number;
  perCoreGbs: number;
  sustainedGbs: number;
  utilisation: number;
  loadedLatencyNs: number;
  allCoresDemandGbs: number;
  allCoresUtilisation: number;
  allCoresLatencyNs: number;
}

export interface BandwidthPoint {
  utilisationPercent: number;
  latencyNs: number;
}

export interface BandwidthSaturation {
  targetPercent: number;
  demandGbs: number;
  threadsNeeded: number;
  cores: number;
  reachable: boolean;
  accessesPerCoreMToTarget: number;
  accessesPerCoreMToCeiling: number;
  rateMultiple: number;
}

export interface BandwidthResponse {
  machines: BandwidthMachine[];
  threads: number;
  accessesPerThreadM: number;
  lineBytes: number;
  demandGbs: number;
  etaPercent: number;
  idleLatencyNs: number;
  serviceNs: number;
  curve: BandwidthPoint[];
  saturation: BandwidthSaturation;
  steps: { step: number; memoryDemandGbs: number; memoryUtilisation: number }[];
  familyCores: number;
  familyPerCoreGbs: number;
  sums: { label: string; expression: string; value: string }[];
  verdict: string;
  note: string;
  demandNote: string;
  moduleNote: string;
}
