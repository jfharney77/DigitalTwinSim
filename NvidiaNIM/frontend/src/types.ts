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
  | "failed";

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
}

export interface StartupState {
  // Failure scenario only: what the fallback start ran out of.
  fallbackUsed?: boolean;
  estimatedGbNeeded?: number;
  memoryShortfallGb?: number;
  backendFailures?: number;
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
}

export interface StartSummary {
  host: string;
  gpus: string;
  selectedProfile: string;
  profileFilesGb: number;
  downloadedGb: number;
  servedFromCacheGb: number;
  secondsToReady: number;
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

export interface StartupResponse {
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
  trace: StartupState[];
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
