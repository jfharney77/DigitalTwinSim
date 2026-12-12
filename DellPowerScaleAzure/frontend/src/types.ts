import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the Dell PowerScale for Microsoft Azure twin. These mirror
// the pydantic models in backend/app/models.py, which serialize
// snake_case → camelCase.

export type RegionKind =
  | "client"
  | "protocol"
  | "namespace"
  | "node"
  | "media"
  | "facility"
  | "vm"
  | "manageddisk"
  | "platform"
  | "replication"
  | "link";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ClusterRegion {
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

export interface ClusterAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ClusterRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where replicated data travels on the map (backend twinkit.flow).
  flowPaths?: FlowPathData[];
}

export type ExtendPhase =
  | "onprem"
  | "deploy"
  | "form"
  | "serve"
  | "pair"
  | "replicate"
  | "incremental"
  | "attach"
  | "steady";

export interface ExtendState {
  step: number;
  phase: ExtendPhase;
  label: string;
  description: string;
  activeRegions: string[];
  elapsedMinutes: number;
  cycleCost: number;
  cloudNodes: number;
  namespaces: number;
  rawCapacityTib: number;
  replicatedPercent: number;
  transferredTb: number;
  linkGbps: number;
  transferMinutes: number;
  targetWritable: boolean;
  formatConversions: number;
  applicationChanges: number;
  dellHardwareInAzure: number;
}

export interface Arithmetic {
  datasetTb: number;
  dailyChangePercent: number;
  linkGbps: number;
  effectiveGbps: number;
  fullSyncHours: number;
  incrementalMinutes: number;
  sourcePath: string;
  targetPath: string;
  protocols: string[];
  cloudNodes: number;
  disksPerNode: number;
  diskTib: number;
  rawCapacityTib: number;
  minCloudNodes: number;
  maxCloudNodes: number;
  maxRawTib: number;
  onPremMaxNodes: number;
}

export interface ExtendResponse {
  trace: ExtendState[];
  arithmetic: Arithmetic | null;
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

// DCI-189: GET /api/schedule.
export interface ScheduleRow {
  intervalMinutes: number;
  label: string;
  jobMinutes: number;
  worstLossMinutes: number;
}

export interface ScheduleBurst {
  intervalMinutes: number;
  burstTb: number;
  jobMinutes: number;
  overruns: boolean;
  startsMissed: number;
  drainMinutes: number;
  worstLossMinutes: number;
}

export interface ScheduleResponse {
  fixedMinutes: number;
  businessHours: number;
  peakUtilisation: number;
  minIntervalMinutes: number;
  rows: ScheduleRow[];
  chips: ScheduleRow[];
  bursts: ScheduleBurst[];
  note: string;
  source: string;
  sourceUrl: string;
}
