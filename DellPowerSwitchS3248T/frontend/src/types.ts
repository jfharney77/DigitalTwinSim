import type { Viz } from "@twinsim/twin-ui";
// Wire types for the S3248T-ON out-of-band visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "core"
  | "uplink"
  | "switch"
  | "power"
  | "rack"
  | "fabric";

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

export interface OpenQuestion {
  title: string;
  detail: string;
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
  openQuestions: OpenQuestion[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type FabricPhase =
  | "off"
  | "power"
  | "redundant"
  | "endpoints"
  | "uplinks"
  | "fabric-down"
  | "supply-pull"
  | "port-fail"
  | "steady";

// What one of the 48 copper ports is doing.
export type PortState = "off" | "free" | "linked" | "failed";

export interface FabricState {
  step: number;
  phase: FabricPhase;
  label: string;
  description: string;
  activeRegions: string[];
  suppliesOn: number;
  switchUp: boolean;
  supplyLoadPct: number;
  racks: number;
  endpointsPerRack: number;
  endpointsTotal: number;
  rackEndpointsLinked: number[];
  endpointsLinked: number;
  endpointsReachable: number;
  idracsTotal: number;
  idracsReachable: number;
  idracsCutOff: number;
  inBandIdracsCutOff: number;
  portsUsed: number;
  portsFailed: number;
  portsFree: number;
  portStates: PortState[];
  endpointDown: string | null;
  uplinksUp: number;
  linkedGbps: number;
  uplinkGbps: number;
  fabricDown: boolean;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface ForwardingFigure {
  mpps: number;
  printed: string;
  source: string;
}

export interface RackRow {
  id: string;
  label: string;
  count: number;
}

export interface BuildRow {
  id: string;
  name: string;
  endpointsPerRack: number;
  racks: number;
  portsUsed: number;
  portsFree: number;
  note: string;
}

export interface Arithmetic {
  buildId: string;
  copperPorts: number;
  copperGbps: number;
  fibrePorts: number;
  fibreGbps: number;
  uplinkPorts: number;
  uplinkGbps: number;
  portSumGbps: number;
  fabricGbps: number;
  comparisonCapacityGbps: number;
  minFrameMpps: number;
  forwardingFigures: ForwardingFigure[];
  comparisonLineRateFrameBytes: number;
  downlinkGbps: number;
  uplinkTotalGbps: number;
  downOverUp: number;
  bufferMb: number;
  latencyUs: number;
  maxWatts: number;
  psuWatts: number;
  loadPctOneSupply: number;
  loadPctTwoSupplies: number;
  btuPublished: number;
  btuFromWatts: number;
  wattsFromBtu: number;
  rackRows: RackRow[];
  secondBmc: boolean;
  endpointsPerRack: number;
  racks: number;
  portsUsed: number;
  portsFree: number;
  builds: BuildRow[];
  illustrativeNote: string;
}

// GET /api/scenarios: another way to cable the row.
export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  endpointsPerRack: number;
  racks: number;
  portsFree: number;
}

export interface FabricResponse {
  trace: FabricState[];
  viz?: Viz | null;
  arithmetic: Arithmetic;
  // null on the default trace.
  scenario: string | null;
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
