import type { Viz } from "@twinsim/twin-ui";
// Wire types for the S5448F-ON leaf-pair visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "spine"
  | "uplink"
  | "leaf"
  | "interconnect"
  | "backup"
  | "logical"
  | "bond"
  | "server";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface FabricRegion {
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

export interface FabricAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: FabricRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type FailurePhase =
  | "fault"
  | "detect"
  | "holddown"
  | "split"
  | "drift"
  | "recover";

export type FabricPhase =
  | FailurePhase
  | "off"
  | "boot"
  | "pair"
  | "bond"
  | "traffic"
  | "stage"
  | "reload"
  | "rejoin"
  | "restore"
  | "steady";

export interface FabricState {
  step: number;
  phase: FabricPhase;
  label: string;
  description: string;
  activeRegions: string[];
  leavesUp: string[];
  leavesForwarding: string[];
  primaryLeaf: string;
  pairFormed: boolean;
  versionsInDomain: number;
  // Image installed on each leaf, by leaf id (1 old, 2 upgraded).
  leafVersions: Record<string, number>;
  bondMembersUp: number;
  bondsUp: number;
  bondsDown: number;
  singleSwitchServersDown: number;
  serverFacingGbps: number;
  uplinkGbps: number;
  capacityPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Only the failure traces (#scenario=) carry these.
  vltiUp?: boolean;
  heartbeatUp?: boolean;
  pairConsistent?: boolean;
  leavesClaimingPrimary?: number;
}

export interface Arithmetic {
  serverPorts: number;
  serverPortGbps: number;
  uplinkPorts: number;
  uplinkPortGbps: number;
  interconnectPorts: number;
  spineUplinkPorts: number;
  servers: number;
  bondGbps: number;
  switchFabricGbps: number;
  oversubscription: number;
  delayRestoreSeconds: number;
  heartbeatSeconds: number;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  basis: string;
  sources: SourceLink[];
}

export interface BuildChoice {
  scenarioId: string;
  label: string;
  outcome: string;
  leavesClaimingPrimary: number;
  capacityPercent: number;
  bondsDown: number;
  pairConsistent: boolean;
}

export interface FabricResponse {
  scenario?: ScenarioInfo;
  builds?: BuildChoice[];
  trace: FabricState[];
  viz?: Viz | null;
  arithmetic: Arithmetic;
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

// DCI-378: the upgrade window (GET /api/plan). Every figure but the 90 s
// default and the port speeds is an estimate, and `basis` says which.
export type Clamp = "none" | "floor" | "ceiling";

export interface PlanConstant {
  id: string;
  label: string;
  value: string;
  basis: "engine" | "dell" | "estimate";
  why: string;
}

export interface UpgradePlan {
  hour: number;
  demandTbps: number;
  excessGbps: number;
  targetP: number;
  delayRestoreS: number;
  clamp: Clamp;
  balanceS: number | null;
  pBlackhole: number;
  deferredTb: number;
  blackholedTb: number;
  weightedCost: number;
  defaultDeferredTb: number;
  defaultBlackholedTb: number;
  defaultCost: number;
  savingPercent: number;
}

export interface LeafPair {
  hourB: number;
  hourA: number;
  hoursApart: number;
  weightedCost: number;
}

export interface KappaRow {
  kappa: number;
  peakDelayS: number;
  peakClamp: Clamp;
  peakCost: number;
  bestHour: number;
  bestCost: number;
}

export interface MedianRow {
  medianS: number;
  defaultPBlackhole: number;
  defaultBlackholeS: number;
  peakDelayS: number;
  peakClamp: Clamp;
}

export interface PlanResponse {
  title: string;
  note: string;
  constants: PlanConstant[];
  demand: { hours: number[]; cv: number; source: string };
  readiness: { medianS: number; logSd: number; meanS: number; source: string };
  kappa: number;
  oneLeafTbps: number;
  fixedSingleLeafS: number;
  defaultDelayS: number;
  delayMinS: number;
  delayMaxS: number;
  defaultPBlackhole: number;
  defaultBlackholeS: number;
  rows: UpgradePlan[];
  bestHour: number;
  peakHour: number;
  peakOverBest: number;
  peakOverBestAtDefault: number;
  defaultOptimalKappaAtPeak: number | null;
  soakHours: number;
  sameNight: LeafPair;
  nextDay: LeafPair;
  kappaStrip: KappaRow[];
  medianStrip: MedianRow[];
}
