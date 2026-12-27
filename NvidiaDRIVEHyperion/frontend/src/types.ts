import type { Viz } from "@twinsim/twin-ui";
// Wire types for the DRIVE Hyperion visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "camera"
  | "radar"
  | "lidar"
  | "ultrasonic"
  | "feed"
  | "compute"
  | "software"
  | "link"
  | "crosscheck"
  | "vehicle";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface VehicleRegion {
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

export interface VehicleAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: VehicleRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type DrivePhase =
  | "parked"
  | "selftest"
  | "ready"
  | "engage"
  | "cruise"
  | "fault"
  | "handover"
  | "mrm"
  | "stopped"
  // The silent-wrong-answer scenario's own phases.
  | "wrong-output"
  | "disagree"
  | "decide"
  // The both-computers-fault scenario's own phases.
  | "second-fault"
  | "fallback";

// What one control channel is doing; "standby" is hot (verified, computing).
export type ChannelState = "off" | "selftest" | "standby" | "driving" | "faulted";

// Whose commands the actuators follow; "held" is the handover gap.
// "vehicle" appears only in the failure scenario: the last-resort stop.
export type Authority = "none" | "a" | "b" | "held" | "vehicle";

export interface DriveState {
  // Failure scenario only: the ledger's fifth column and the stop it paid for.
  authorityMsVehicle?: number;
  fallbackStopMetres?: number;
  // Silent-wrong-answer scenario only: sideways distance, and who is talking.
  commandErrorMm?: number;
  disagreeMs?: number;
  peakOffsetMm?: number;
  heartbeats?: boolean[];
  faultLocated?: boolean;
  step: number;
  phase: DrivePhase;
  label: string;
  description: string;
  activeRegions: string[];
  failedRegions: string[];
  // Channel A first, then B.
  channelStates: ChannelState[];
  authority: Authority;
  automated: boolean;
  speedKph: number;
  safeControllers: number;
  elapsedMs: number;
  durationMs: number;
  // The four columns sum to elapsedMs exactly.
  authorityMsA: number;
  authorityMsB: number;
  authorityMsHeld: number;
  authorityMsNobody: number;
  // Both exist to be zero.
  secondsWithoutASafeController: number;
  singlePointsOfFailure: number;
  // Not zero after the fault, and shown.
  handoverGapMs: number;
  handoverGapMetres: number;
  shadowMs: number;
  cycleCost: number;
}

export interface DriveResponse {
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
  // Present only on the silent-wrong-answer response.
  rule?: string;
  rules?: ArbitingRule[];
  laneMarginMm?: number;
  laneEdgeMs?: number;
  wrongAccelMmS2?: number;
  trace: DriveState[];
  viz?: Viz | null;
  // Leveled landing prose (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // The same ledger on a cold-standby and a single-computer design.
  counterfactuals: Stat[];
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

// One way of deciding which of two disagreeing computers to believe.
export interface ArbitingRule {
  id: string;
  name: string;
  detectMs: number;
  how: string;
  cannotCatch: string;
  locates: boolean;
}

// What the command hold costs (DCI-354), from backend/app/holdcost.py.
export interface HoldCostRow {
  id: string;
  manoeuvre: string;
  frozen: string;
  errorKind: "lateral" | "headway";
  errorMm: number;
  atBudgetMm: number;
  ofMm: number;
  share: number;
  shareAtBudget: number;
  assumption: string;
}

export interface HoldCostResponse {
  speedKph: number;
  speedMps: number;
  holdMs: number;
  budgetMs: number;
  headwayS: number;
  headwayGapMm: number;
  laneMarginMm: number;
  rows: HoldCostRow[];
  summary: string;
  note: string;
  contrast: Stat;
  sources: SourceLink[];
}
