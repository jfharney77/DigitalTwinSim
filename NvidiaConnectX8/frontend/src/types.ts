import type { Viz } from "@twinsim/twin-ui";
import type { FlowPathData } from "@twinsim/twin-ui";
// Wire types for the ConnectX-8 SuperNIC visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "application"
  | "kernelstack"
  | "hostmemory"
  | "control"
  | "gpumemory"
  | "pcie"
  | "nic"
  | "link";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface PathRegion {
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

export interface DataPath {
  id: string;
  kind: "rdma" | "socket";
  label: string;
  regionIds: string[];
  description: string;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface PathAnatomy {
  // Where the payload moves and which trace field gives its rate.
  flowPaths?: FlowPathData[];
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PathRegion[];
  paths: DataPath[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type TransferPhase =
  | "idle"
  | "open"
  | "register"
  | "connect"
  | "armed"
  | "transfer"
  | "complete"
  | "reuse"
  | "teardown";

export type QueuePairState = "none" | "reset" | "init" | "rtr" | "rts";

export interface TransferState {
  step: number;
  // Failure scenario only (registration-fails).
  failedRegions?: string[];
  registrationRefused?: boolean;
  requestedGb?: number;
  pinnableGb?: number;
  silentFallbacks?: number;
  phase: TransferPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // Computed from the RDMA path on the map; exist to be zero.
  hostMemoryCopies: number;
  kernelCrossingsPerMessage: number;
  controlPathKernelCalls: number;
  pinnedGb: number;
  queuePairState: QueuePairState;
  messagesCompleted: number;
  payloadDeliveredGb: number;
  linkGbps: number;
  // The socket path on the same map, per message and as running totals.
  cfHostMemoryCopies: number;
  cfKernelCrossingsPerMessage: number;
  cfHostBytesWrittenGb: number;
  cfKernelCrossings: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface PathModel {
  tensorGb: number;
  messageGb: number;
  linkGbps: number;
  rdmaHostMemoryCopies: number;
  rdmaKernelCrossingsPerMessage: number;
  socketHostMemoryCopies: number;
  socketKernelCrossingsPerMessage: number;
  setupMs: number;
  transferMs: number;
  socketTransferMs: number;
}

// One trace the twin can play (GET /api/scenarios).
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  // What is documented and what is this twin's reading.
  basis: string;
  sources: { label: string; url: string }[];
}

export interface TransferResponse {
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
  trace: TransferState[];
  viz?: Viz | null;
  arithmetic: PathModel | null;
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

// The registration-cache panel (backend/app/regcache.py).
export interface CacheInputs {
  buffers: number;
  alpha: number;
  cache: number;
  messageGb: number;
  pipelined: boolean;
}

export interface CacheRow {
  cacheBuffers: number;
  hitRate: number;
  perMessageMs: number;
  linkShare: number;
  linkGbps: number;
  pipelinedMs: number;
  pipelinedShare: number;
}

export interface CachePlan {
  inputs: CacheInputs;
  strategy: string;
  strategyLabel: string;
  hitRate: number;
  perMessageMs: number;
  linkShare: number;
  linkGbps: number;
  poolGb: number;
  registerMs: number;
  transferMs: number;
  hiddenFromGb: number;
  breakEvenGb: number;
  table: CacheRow[];
  title: string;
  explanation: string;
  basis: string;
}

// The PCIe path panel (backend/app/pcie.py).
export type AdapterLink = "gen4" | "gen5" | "gen6" | "gen5-aux";
export type GpuLink = "gen4" | "gen5" | "gen6";

export interface PathInputs {
  adapterA: AdapterLink;
  gpuA: GpuLink;
  adapterB: AdapterLink;
  gpuB: GpuLink;
  payloadBytes: number;
}

export interface PathHop {
  id: string;
  label: string;
  gbps: number;
  limiting: boolean;
  // For the pipe drawing: what the hop is and the link it runs on.
  role: string;
  link: string;
}

export interface PathRow {
  adapter: AdapterLink;
  gpu: GpuLink;
  adapterLabel: string;
  gpuLabel: string;
  pathGbps: number;
  transferMs: number;
}

export interface PathPlan {
  inputs: PathInputs;
  hops: PathHop[];
  pathGbps: number;
  transferMs: number;
  tensorGb: number;
  portGbps: number;
  portMs: number;
  // The path's ceiling as a share of the port's rate, percent.
  lineRateUsedPercent: number;
  genFourGbps: number;
  genFiveGbps: number;
  genSixGbps: number;
  bothLinksGbps: number | null;
  table: PathRow[];
  title: string;
  explanation: string;
  auxNote: string;
  basis: string;
  sources: { label: string; url: string }[];
}
