import type { Viz } from "@twinsim/twin-ui";
// Wire types for the NativeEdge visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "endpoint"
  | "network"
  | "identity"
  | "orchestrator"
  | "blueprint"
  | "catalog"
  | "policy"
  | "observability";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface PlatformRegion {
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

export interface PlatformMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PlatformRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type OnboardPhase =
  | "crated"
  | "power"
  | "attest"
  | "onboard"
  | "provision"
  | "blueprint"
  | "workload"
  | "managed"
  // failure scenarios only
  | "quarantine"
  | "replace"
  | "recovered"
  // voucher-missing only
  | "looking"
  | "waiting"
  | "registered"
  | "proving"
  | "claimed";

export interface OnboardState {
  step: number;
  phase: OnboardPhase;
  label: string;
  description: string;
  activeRegions: string[];
  endpointsOnline: number;
  operatorActions: number;
  trustEstablished: boolean;
  progressPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Present only on failure-scenario traces (backend ScenarioState).
  endpointTrust?: Record<string, boolean>;
  failedEndpoints?: string[];
  deployedTo?: string[];
  recoveryActions?: number;
  // Present only on the voucher-missing trace (backend VoucherState).
  waitingEndpoints?: string[];
  centralActions?: number;
  waitingSeconds?: number;
}

export interface ComparisonRow {
  case: string;
  wrong: string;
  acts: string;
  goesBack: string;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  heroLabel: string;
  sources: SourceLink[];
  illustrative: string;
  intro: string;
}

export interface OnboardResponse {
  scenario?: ScenarioInfo;
  trace: OnboardState[];
  viz?: Viz | null;
  // Scenario-only map blocks and the two-failure comparison.
  extraRegions?: PlatformRegion[];
  comparison?: ComparisonRow[];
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

export interface AvailabilityCase {
  id: string;
  label: string;
  downFraction: number;
  hoursPerSite: number;
  siteHours: number;
}

export interface AvailabilityLever {
  id: string;
  label: string;
  mtbfHours: number;
  repairHours: number;
  witnessAvailability: number;
  siteHours: number;
}

export interface Availability {
  mtbfHours: number;
  repairHours: number;
  witnessAvailability: number;
  witnessOutageHours: number;
  sites: number;
  cases: AvailabilityCase[];
  causes: AvailabilityCase[];
  firstOrderDown: number;
  repairVisitsPerYear: number;
  exposedSiteHours: number;
  levers: AvailabilityLever[];
  quorumRule: string;
  visitsNote: string;
  useCaseNote: string;
  sources: { label: string; url: string }[];
}

export interface AvailabilityRequest {
  mtbfHours: number;
  repairHours: number;
  witnessAvailability: number;
  witnessOutageHours: number;
  sites: number;
  level: number;
}

export interface WanRequest {
  imageGb: number;
  upMin: number;
  downMin: number;
  level: number;
}

export interface WanRow {
  linkMbps: number;
  cleanMin: number;
  resumeMin: number;
  restartMin: number;
  expectedOutages: number;
}

export interface WanProvision {
  inputs: {
    id: string;
    label: string;
    value: number;
    unit: string;
    basis: string;
  }[];
  totalGb: number;
  traceProvisionS: number;
  impliedLinkMbps: number;
  linkUpFraction: number;
  selected: WanRow;
  rows: WanRow[];
  lesson: string;
}
