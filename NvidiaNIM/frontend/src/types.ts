import type { Viz } from "@twinsim/twin-ui";
// Wire types for the NVIDIA NIM visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "client"
  | "proxy"
  | "manifest"
  | "selector"
  | "downloader"
  | "backend"
  | "gpu"
  | "cache"
  | "edge"
  | "registry";

export type Zone = "client" | "api" | "container" | "host" | "edge" | "outside";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface StackRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Where the region lives; the renderer outlines the container and the
  // host from this field.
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

export interface StackAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: StackRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type StartupPhase =
  | "stopped"
  | "proxy"
  | "detect"
  | "select"
  | "download"
  | "load"
  | "ready"
  | "request"
  | "restart"
  | "rehost"
  | "unchanged"
  // The no-profile-fits scenario adds one phase.
  | "failed"
  // The probe-too-short scenario adds three.
  | "killed"
  | "stuck";

export type Fit = "compatible" | "low-memory" | "incompatible";

// One manifest profile as the selector saw it on the current host.
export interface ProfileVerdict {
  description: string;
  precision: string;
  tensorParallel: number;
  weightsGb: number;
  estimatedGbPerGpu: number;
  fit: Fit;
  selected: boolean;
  // The context arithmetic (illustrative model shape): the longest context
  // one sequence can have in the memory the profile leaves, in 16-token
  // blocks, and how many full-context sequences fit. 0 when nothing fits.
  maxContextTokens: number;
  concurrentAtFullContext: number;
}

export interface StartupState {
  // Failure scenario only: what the fallback start ran out of.
  fallbackUsed?: boolean;
  estimatedGbNeeded?: number;
  memoryShortfallGb?: number;
  backendFailures?: number;
  // probe-too-short only: the attempt on screen.
  attempt?: number;
  attemptSeconds?: number;
  budgetSeconds?: number;
  step: number;
  phase: StartupPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // The two hero counters: zero on every step.
  applicationCodeChanges: number;
  bytesDownloadedOnRestart: number;
  host: string;
  gpuCount: number;
  gpuMemoryGbEach: number;
  containerStarts: number;
  profiles: ProfileVerdict[];
  profilesInManifest: number;
  profilesCompatible: number;
  selectedProfile: string;
  profileFilesGb: number;
  downloadedThisStartGb: number;
  servedFromCacheGb: number;
  cacheGb: number;
  downloadedTotalGb: number;
  weightsInGpuMemoryGb: number;
  proxyUp: boolean;
  backendUp: boolean;
  live: boolean;
  ready: boolean;
  requestsServed: number;
  requestPath: string;
  requestModel: string;
  secondsToReady: number;
  clockSeconds: number;
  cycleCost: number;
  // One more sentence for the step; "" except on the ready step.
  contextNote: string;
}

export interface StartSummary {
  host: string;
  gpus: string;
  selectedProfile: string;
  profileFilesGb: number;
  downloadedGb: number;
  servedFromCacheGb: number;
  secondsToReady: number;
  // Conversations of 8,192 tokens the selected profile holds at once.
  concurrentAt8k: number;
}

// One profile on one host, as the context arithmetic sees it.
export interface ContextFitRow {
  host: string;
  gpus: string;
  profile: string;
  fit: Fit;
  selected: boolean;
  kvFreeGb: number;
  maxContextTokens: number;
  concurrentAtFullContext: number;
  concurrentAt8k: number;
}

// The Explain entry for the context arithmetic. Every number the page
// shows about context length comes from here or from the profile verdicts.
export interface ContextFit {
  title: string;
  shapeLabel: string;
  formula: string;
  worked: string;
  layers: number;
  kvHeads: number;
  headDim: number;
  vectorsPerHead: number;
  kvDtype: string;
  bytesPerKvElement: number;
  kvBytesPerToken: number;
  maxModelLen: number;
  fullContextKvBytes: number;
  fullContextKvGb: number;
  kvBlockTokens: number;
  bytesPerBlock: number;
  referenceContextTokens: number;
  explanation: string;
  blockBasis: string;
  notModelled: string;
  rows: ContextFitRow[];
  sources: SourceLink[];
}

// The two claims as arithmetic over the trace (sizes and timings
// illustrative; the comparison is computed).
export interface Ledger {
  starts: StartSummary[];
  requestOnFirstHost: Record<string, unknown>;
  requestOnSecondHost: Record<string, unknown>;
  fieldsCompared: number;
  applicationCodeChanges: number;
  profilesChosen: string[];
  bytesDownloadedOnRestart: number;
  bytesDownloadedOnRestartWithoutVolume: number;
}

export type CacheMode = "container" | "volume-resume" | "volume-restart";

export interface ProbeAttempt {
  number: number;
  downloadedGb: number;
  fromCacheGb: number;
  seconds: number;
  ready: boolean;
}

export interface ProbeHost {
  host: string;
  profile: string;
  coldSeconds: number;
  warmSeconds: number;
  minimumThreshold: number;
  minimumThresholdWarm: number;
  // 0 when no attempt ever becomes ready.
  readyOnAttempt: number;
  attempts: ProbeAttempt[];
}

export interface ProbeDefault {
  source: string;
  initialDelaySeconds: number | null;
  periodSeconds: number;
  failureThreshold: number;
  budgetSeconds: number;
}

// The probe-too-short scenario's calculator.
export interface ProbeReadout {
  failureThreshold: number;
  periodSeconds: number;
  budgetSeconds: number;
  cache: CacheMode;
  scenarioFailureThreshold: number;
  maxFailureThreshold: number;
  cacheOptions: { id: CacheMode; label: string }[];
  hosts: ProbeHost[];
  defaults: ProbeDefault[];
}

export interface StartupResponse {
  // Present only on the probe-too-short response.
  probe?: ProbeReadout;
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
  trace: StartupState[];
  // The context arithmetic's Explain entry (optional, additive).
  contextFit?: ContextFit | null;
  viz?: Viz | null;
  // Absent on the failure scenario: no start completes.
  ledger?: Ledger;
  // Leveled landing prose for the startup page (backend/app/anatomy.py).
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

// One trace the twin can play, as GET /api/scenarios lists it.
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  whatFails: string;
  whatHolds: string;
  basis: string;
  sources: SourceLink[];
}

// Many hosts starting at once (GET /api/fleet, DCI-264).
export interface FleetPath {
  downloadS: number;
  readyS: number;
  registryGb: number;
}

export interface FleetRow {
  hosts: number;
  direct: FleetPath;
  sharedCache: FleetPath;
}

export interface FleetResponse {
  profile: string;
  profileGb: number;
  hostLinkGbps: number;
  hostLinkChoices: number[];
  uplinkGbps: number;
  cacheGbps: number;
  registryClientGbps: number | null;
  fixedS: number;
  loadS: number;
  crossoverHosts: number | null;
  selected: FleetRow;
  rows: FleetRow[];
  sweep: FleetRow[];
  explanation: string;
  caution: string;
  basis: string;
}
