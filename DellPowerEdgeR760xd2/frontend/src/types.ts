import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R760xd2 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "storage"
  | "cooling"
  | "cpu"
  | "dimm"
  | "riser"
  | "boot"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ServerRegion {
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

export interface ServerAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ServerRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type AirflowPhase =
  | "build"
  | "rules"
  | "front-row"
  | "middle-row"
  | "processors"
  | "rear-module"
  | "fans-settle"
  | "fan-fails"
  | "fans-resettle"
  | "exhaust";

export type Setter =
  | "cpu"
  | "front-disk"
  | "middle-disk"
  | "rear-disk"
  | "floor"
  | "over-limit"
  | "";

export interface RuleLine {
  part: string;
  name: string;
  verdict: string;
  note: string;
  table: string;
  refused: boolean;
}

export interface PartMargin {
  part: "cpu" | "front-disk" | "middle-disk" | "rear-disk";
  name: string;
  tempC: number;
  limitC: number;
  marginK: number; // limit minus temperature; negative = over
}

// The twin's airflow with a failed fan: an estimate, not a Dell limit.
export interface FanFailure {
  fansAlive: number;
  setsFans: Setter;
  fanDutyPct: number;
  bindingPart: PartMargin["part"];
  margins: PartMargin[];
  verdict: string;
  planner: string;
  roomLimitC: number | null;
  roomLimitNoRearC: number | null;
  twoOutPart: PartMargin["part"];
  twoOutTempC: number;
  twoOutMarginK: number;
  twoOutRoomLimitC: number | null;
  note: string;
  dellNote: string;
}

export interface BuildSummary {
  tdpWatts: number;
  config: string;
  configLabel: string;
  configuration: number;
  rearFitted: boolean;
  rearLabel: string;
  rearKind: string;
  rearDrives: number;
  gpu: string;
  dimmGb: number;
  boss: string;
  psus: number;
  roomC: number;
  ashrae: string;
  ceilingC: number | null;
  ceilingPart: string;
  ceilingNote: string;
  ceilingTable: string;
  lines: RuleLine[];
  refused: boolean;
  reason: string;
  setsFans: Setter;
  fanDutyPct: number;
  overLimit: boolean;
  fanFailure?: FanFailure; // only with ?fail=1
}

export interface AirflowState {
  step: number;
  phase: AirflowPhase;
  label: string;
  description: string;
  activeRegions: string[];
  inletC: number;
  fanDutyPct: number;
  airflowCfm: number;
  mCpWPerK: number;
  frontAirC: number | null;
  middleAirC: number | null;
  cpuInletC: number | null;
  cpuCaseC: number | null;
  rearAirC: number | null;
  exhaustC: number | null;
  frontDiskC: number | null;
  middleDiskC: number | null;
  rearDiskC: number | null;
  frontDrivesWatts: number;
  middleDrivesWatts: number;
  cpuWatts: number;
  otherWatts: number;
  rearDrivesWatts: number;
  systemWatts: number;
  cpuMarginK: number | null;
  diskMarginK: number | null;
  setsFans: Setter;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface AirflowResponse {
  build: BuildSummary;
  trace: AirflowState[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
}

// The build the page asks for: ids from GET /api/options.
export interface BuildRequest {
  tdp: number;
  config: string;
  rear: boolean;
  gpu: string;
  dimmGb: number;
  boss: string;
  psus: number;
  roomC: number;
}

export interface ConfigOption {
  id: string;
  label: string;
  configuration: number;
  rear: string;
  figure: string;
}

export interface Options {
  tdps: number[];
  configs: ConfigOption[];
  gpus: string[];
  dimmsGb: number[];
  boss: string[];
  psus: number[];
  roomsC: number[];
  default: BuildRequest;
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
  build: BuildRequest | null;
}
