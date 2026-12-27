import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge XR5610 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "cpu"
  | "dimm"
  | "gpu"
  | "storage"
  | "boot"
  | "network"
  | "management"
  | "cooling"
  | "power"
  | "filter";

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

export type OrderPhase =
  | "order"
  | "rack"
  | "power-on"
  | "warm"
  | "filter"
  | "psu-failed"
  | "cooled"
  | "replaced";
export type Chassis = "front" | "rear";

export interface OrderState {
  step: number;
  phase: OrderPhase;
  label: string;
  description: string;
  activeRegions: string[];
  chassis: string;
  chassisChosen: boolean;
  altitudeM: number;
  ambientC: number;
  ceilingC: number;
  otherCeilingC: number;
  orientationCostC: number;
  bindingParts: string[];
  headroomC: number;
  partsAtTheirLine: string[];
  partsRunningAboveTheirLine: number;
  otherChassisPartsAboveTheirLine: number;
  feed: string;
  psusOnline: number;
  filterChangeDue: boolean;
  cycleCost: number;
  // Scenario psu-fail only; absent from the default order.
  serverUp?: boolean;
  ceilingNowC?: number;
  failedSupply?: string;
  partsAboveTheirLine?: string[];
}

export interface SupplyRow {
  buildId: string;
  name: string;
  chassis: string;
  twoSuppliesC: number | null;
  oneSupplyC: number | null;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
}

export interface PartLine {
  partId: string;
  name: string;
  kind: string;
  regionIds: string[];
  frontC: number | null;
  rearC: number | null;
  frontTable: string;
  rearTable: string;
  inBuild: boolean;
}

export interface BuildRow {
  id: string;
  name: string;
  parts: string[];
  frontC: number | null;
  rearC: number | null;
  orientationCostC: number | null;
  frontBinding: string[];
  rearBinding: string[];
  why: string;
}

export interface RegionLine {
  regionId: string;
  frontC: number | null;
  rearC: number | null;
}

export interface OrderResponse {
  buildId: string;
  buildName: string;
  trace: OrderState[];
  viz?: Viz | null;
  parts: PartLine[];
  builds: BuildRow[];
  regionLines: RegionLine[];
  altitudeCase: string[];
  openQuestions: string[];
  introTitle: string;
  intro: string;
  scenario?: string;
  supplyRows?: SupplyRow[];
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
