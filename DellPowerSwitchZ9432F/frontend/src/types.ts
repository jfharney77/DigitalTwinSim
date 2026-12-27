import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Z9432F-ON visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind = "air" | "supply" | "fan" | "cpu" | "asic" | "optics" | "ports";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface SwitchRegion {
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

export interface OpenQuestion {
  title: string;
  detail: string;
}

export interface SwitchAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: SwitchRegion[];
  stats: Stat[];
  openQuestions: OpenQuestion[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type SwitchPhase =
  | "off"
  | "standby"
  | "boot"
  | "optics"
  | "links"
  | "traffic"
  | "fanfault"
  | "psufault"
  | "steady";

export type Airflow = "io-to-psu" | "psu-to-io";
export type LineVoltage = "200-240" | "100-127";
export type Verdict = "fits" | "fits-high-power" | "to-confirm" | "rejected" | "empty";

export interface PortOptic {
  port: number;
  watts: number;
  ceilingWatts: number;
  verdict: Verdict;
  reason: string;
  checked: boolean;
  powered: boolean;
  linkUp: boolean;
}

export interface SwitchState {
  step: number;
  phase: SwitchPhase;
  label: string;
  description: string;
  activeRegions: string[];
  airflow: Airflow;
  lineVoltage: LineVoltage;
  switchOn: boolean;
  nosUp: boolean;
  suppliesOk: number;
  suppliesRedundant: boolean;
  fansOk: number;
  coolingWithinRating: boolean;
  portOptics: PortOptic[];
  opticsPlugged: number;
  opticsWatts: number;
  opticsAskedWatts: number;
  opticsCeilingWatts: number;
  highPowerPortsUsed: number;
  highPowerPortsAllowed: number;
  rejectedOptics: number[];
  opticsOverBudget: number;
  reverseAirflowOverBudget: number;
  opticsToConfirm: number;
  linksUp: number;
  linkGbps: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface CeilingCase {
  id: string;
  name: string;
  sum: string;
  opticsWatts: number;
  shareOfMaxPercent: number;
  chassisEstimateWatts: number;
  note: string;
}

export interface BuildRow {
  id: string;
  name: string;
  airflow: Airflow;
  lineVoltage: LineVoltage;
  opticsAskedWatts: number;
  opticsWatts: number;
  opticsOverBudget: number;
  opticsToConfirm: number;
  linksUp: number;
  survivesSupplyLoss: boolean;
  note: string;
}

export interface Forwarding {
  publishedBpps: number;
  ppsPerPortMpps: number;
  ppsPerPortBothWaysMpps: number;
  lineRateFloorBytes: number;
  lineRateFloorBothWaysBytes: number;
  minFramePortMpps: number;
  minFrameBoxBpps: number;
  assumption: string;
}

export interface PowerBand {
  typicalWatts: number;
  maxWatts: number;
  headroomWatts: number;
  computedBtuPerHour: number;
  computedAmpsAt200: number;
  computedAmpsAt100: number;
  supplies: number;
  fans: number;
  fansNeeded: number;
  provenance: string;
}

export interface Arithmetic {
  buildId: string;
  airflow: Airflow;
  lineVoltage: LineVoltage;
  qsfpDdPorts: number;
  qsfpDdGbps: number;
  sfpPlusPorts: number;
  portSumGbps: number;
  publishedCapacityGbps: number;
  switchChip: string;
  allPortWatts: number;
  highPowerWatts: number;
  highPowerPorts: number;
  opticsAskedWatts: number;
  opticsWatts: number;
  opticsCeilingWatts: number;
  opticsShareOfMaxPercent: number;
  chassisAssumption: string;
  reverseThreshold: string;
  whichFourPorts: string;
  ceilings: CeilingCase[];
  builds: BuildRow[];
  forwarding: Forwarding;
  bufferMb: number;
  bufferPerPortMb: number;
  bufferPerPortUs: number;
  power: PowerBand;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  opticsOverBudget: number;
  opticsWatts: number;
  linksUpAfterSupplyLoss: number;
}

export interface SwitchResponse {
  trace: SwitchState[];
  viz: Viz | null;
  arithmetic: Arithmetic;
  scenario: string | null;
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
