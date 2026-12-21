import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the BlueField-3 DPU visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "workload"
  | "hostos"
  | "hostcpu"
  | "hostmemory"
  | "platformbmc"
  | "link"
  | "functions"
  | "armcores"
  | "dpumemory"
  | "dpuos"
  | "pipeline"
  | "dpubmc"
  | "ports"
  | "oobport"
  | "network"
  | "operator";

export type Zone = "host" | "platform" | "boundary" | "dpu" | "outside";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface DpuRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which side of the boundary the region is on. The renderer outlines the
  // host and the DPU from this field.
  zone: Zone;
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

export interface DpuAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: DpuRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where packets travel on the map; the rates are trace fields.
  flowPaths?: FlowPathData[];
}

export type TenantPhase =
  | "off"
  | "dpuboot"
  | "lockdown"
  | "program"
  | "handover"
  | "firstpacket"
  | "fastpath"
  | "compromise"
  | "quarantine"
  | "limits"
  | "aftermath";

export type DpuMode = "off" | "dpu" | "zero-trust" | "nic";

export interface InfraTask {
  id: string;
  label: string;
  regionId: string;
  cores: number;
}

export interface HostAttempt {
  id: string;
  label: string;
  channel: "rshim" | "fw-flash" | "port-owner" | "counters" | "tracer" | "traffic";
  effect: "change" | "read";
  outcome: "refused" | "allowed" | "dropped" | "forwarded";
}

export interface PacketBatch {
  label: string;
  count: number;
  path: "arm" | "hardware";
  verdict: "forward" | "drop";
}

export interface TenantState {
  step: number;
  phase: TenantPhase;
  label: string;
  description: string;
  activeRegions: string[];
  dpuMode: DpuMode;
  dpuUp: boolean;
  hostPowered: boolean;
  tenantHasRoot: boolean;
  hostHostile: boolean;
  quarantined: boolean;
  tasks: InfraTask[];
  attempts: HostAttempt[];
  batches: PacketBatch[];
  // Hero counter one: computed by the backend from where each task runs.
  // Exists to be 0.
  hostCoresSpentOnInfrastructure: number;
  hostCores: number;
  hostCoresForTenant: number;
  dpuArmCoresBusy: number;
  // Hero counter two: computed by the backend from the attempt ledger and
  // the card's mode. Exists to be 0, after the attempts are made.
  hostAttemptsTotal: number;
  policyChangesFromHost: number;
  hostReadsOfDpuState: number;
  policyRules: number;
  policyVersion: number;
  policyChangesFromOperator: number;
  packetsFromHost: number;
  packetsForwarded: number;
  packetsDropped: number;
  packetsViaArm: number;
  packetsInHardware: number;
  flowsOffloaded: number;
  // This step alone, summed from `batches`: what the flow markers follow.
  packetsForwardedAtStep?: number;
  packetsDroppedAtStep?: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface ModeRow {
  id: string;
  label: string;
  armCores: string;
  hostCoresSpentOnInfrastructure: number;
  attemptsMade: number;
  policyChangesFromHost: number;
  hostReadsOfDpuState: number;
  basis: string;
}

export interface TenantResponse {
  trace: TenantState[];
  viz?: Viz | null;
  modes: ModeRow[];
  hostCores: number;
  dpuArmCores: number;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Which scenario this trace is; "healthy" is the happy path.
  scenario?: string;
}

// GET /api/scenarios: one selectable trace (backend/app/scenarios.py).
export interface Scenario {
  id: string;
  name: string;
  summary: string;
  intro: string;
  reading: string;
  phases: string[];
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

// GET /api/slowpath: the slow-path planner (backend/app/slowpath.py).
export interface SlowPathPoint {
  packetsPerFlow: number;
  newFlowsPerS: number;
  coresNeeded: number;
  deliveredGbps: number;
  slowPathShare: number;
  atLineRate: boolean;
}

export interface SlowPathData {
  title: string;
  explain: string;
  forbiddenNote: string;
  limits: string;
  lineRateGbps: number;
  dpuArmCores: number;
  busyCores: number;
  freeCores: number;
  microsecondsPerNewFlow: number;
  armFlowsPerS: number;
  defaultFrameId: string;
  defaultPacketsPerFlow: number;
  frames: {
    id: string;
    label: string;
    wireBytes: number;
    packetsPerS: number;
    breakEvenPackets: number;
    points: SlowPathPoint[];
  }[];
}

// GET /api/datapath: the data path priced in host cores (backend/app/datapath.py).
export interface DataPathPoint {
  loadPct: number;
  offeredGbps: number;
  packetsPerS: number;
  switchingCores: number;
  encryptionCores: number;
  dataPathCores: number;
  hostCoresNeeded: number;
  tenantCores: number;
  shortfallCores: number;
  carriedShare: number;
  droppedPacketsPerS: number;
}

export interface DataPathSwitchRate {
  id: string;
  label: string;
  mppsPerCore: number;
  kind: "measured" | "estimate";
  basis: string;
}

export interface DataPathMix {
  id: string;
  label: string;
  meanFrameBytes: number;
  packetsPerSAtLineRate: number;
  cryptoGbpsPerCore: number;
  cases: { switchRateId: string; points: DataPathPoint[] }[];
}

export interface DataPathData {
  title: string;
  explain: string;
  thirdCaseNote: string;
  ratesNote: string;
  limits: string;
  vendorClaim: string;
  vendorClaimCores: number;
  lineRateGbps: number;
  wireOverheadBytes: number;
  hostCores: number;
  dpuModeHostCores: number;
  nicModeHostCores: number;
  pipelineCores: number;
  encryptedShare: number;
  defaultMixId: string;
  defaultLoadPct: number;
  defaultSwitchRateId: string;
  switchRates: DataPathSwitchRate[];
  mixes: DataPathMix[];
}

/** Which position of the data-path panel is showing. */
export interface DataPathChoice {
  mixId: string;
  loadPct: number;
  rateId: string;
}
