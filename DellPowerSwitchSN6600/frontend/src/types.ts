import type { FlowPathData } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
// Wire types for the SN6600-LD visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "power"
  | "management"
  | "manifold"
  | "switch"
  | "cdu"
  | "facility"
  | "optics"
  | "asic"
  | "cpu"
  | "coldplate"
  | "coupling";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface RackRegion {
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

export interface RackAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: RackRegion[];
  // Where coolant, power or data travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type BringUpPhase =
  | "off"
  | "seat"
  | "fill"
  | "verify"
  | "power"
  | "nos"
  | "linktrain"
  | "traffic"
  | "steady"
  // The flow-lost scenario only.
  | "flowlost"
  | "heating"
  | "warning"
  | "shutdown"
  | "restore"
  | "reverify"
  | "repower"
  | "relink";

export interface RackState {
  step: number;
  phase: BringUpPhase;
  label: string;
  description: string;
  activeRegions: string[];
  switchesFlooded: number;
  flowLpm: number;
  itWatts: number;
  liquidWatts: number;
  airWatts: number;
  fansInRack: number;
  coolantRiseC: number;
  linksUp: number;
  switchingTbps: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Only on the starved-branch scenario's added step (switch 1 first).
  branchFlowLpm?: number[];
  branchRiseC?: number[];
  // Only on the flow-lost scenario's added steps.
  coolantTempC?: number;
  secondsSinceFlowLost?: number | null;
  heatStoredKj?: number;
  flowVerified?: boolean;
}

export interface FlowLossResponse {
  switchWatts: number;
  copperKg: number;
  copperCpJPerKgK: number;
  defaultCoolantL: number;
  defaultHeadroomK: number;
  defaultSeconds: number;
  startTempC: number;
  limitTempC: number;
  coolantOptionsL: number[];
  headroomOptionsK: number[];
  cases: { coolantL: number; headroomK: number; heatCapacityJPerK: number; seconds: number }[];
  bands: { asicC: string; status: string; action: string }[];
  intro: string;
  airCooled: string;
  protection: string;
  provenance: string;
  sources: SourceLink[];
}

export interface Scenario {
  id: string;
  name: string;
  summary: string;
}

export interface BranchCase {
  k: number;
  starvedFlowLpm: number;
  otherFlowLpm: number;
  starvedRiseC: number;
  otherRiseC: number;
  rackFlowLpm: number;
  mixedRiseC: number;
  manifoldPsi: number;
  returnAtMaxSupplyC: number;
}

export interface BranchPump {
  id: string;
  name: string;
  meterNote: string;
  cases: BranchCase[];
}

export interface BranchesResponse {
  switches: number;
  healthyFlowLpm: number;
  healthyRiseC: number;
  designFlowLpm: number;
  switchWatts: number;
  intro: string;
  provenance: string;
  pumps: BranchPump[];
  tolerances: {
    riseLimitC: number;
    minFlowLpm: number;
    kConstantFlow: number;
    kConstantPressure: number;
  }[];
}

export interface Arithmetic {
  switchesPerRack: number;
  switchTbps: number;
  rackTbps: number;
  portsPerSwitch: number;
  switchTypicalWatts: number;
  switchFlowLpm: number;
  rackFlowLpm: number;
  fanUnitsPerSwitch: number;
  rackUnitsPerSwitch: number;
  supplyMinC: number;
  supplyMaxC: number;
  airSiblingTypicalWatts: number;
  airSiblingFanUnits: number;
  airSiblingRackUnits: number;
}

export interface BringUpResponse {
  trace: RackState[];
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
