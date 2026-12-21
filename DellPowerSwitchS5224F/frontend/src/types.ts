import type { Viz } from "@twinsim/twin-ui";
// Wire types for the S5224F-ON rack visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "spine"
  | "uplink"
  | "switch"
  | "power"
  | "interconnect"
  | "backup"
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
  | "nos"
  | "ports"
  | "vlt"
  | "serve"
  | "stage"
  | "reload"
  | "rejoin"
  | "steady";

// What one of a switch's four QSFP28 ports is doing.
export type UplinkRole = "spine" | "vlti" | "idle" | "off";

export interface FabricState {
  step: number;
  phase: FabricPhase;
  label: string;
  description: string;
  activeRegions: string[];
  switchesUp: string[];
  switchesForwarding: string[];
  pairFormed: boolean;
  portsUp25: number;
  portsUp100: number;
  servers: number;
  downGbps: number;
  uplinkGbps: number;
  oversub: number;
  rackUplinkGbps: number;
  vltiOn: "100g" | "25g" | "none";
  vltiPorts: number;
  vltiLive: boolean;
  uplinkRolesA: UplinkRole[];
  uplinkRolesB: UplinkRole[];
  serversDualHomed: number;
  serversSingleHomed: number;
  serverGbpsAvailable: number;
  serversDown: number;
  singleSwitchServersDown: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface ForwardingFigure {
  mpps: number;
  printed: string;
  source: string;
}

export interface PowerBand {
  typicalWatts: number;
  maxWatts: number;
  headroomWatts: number;
  ampsAt110: number;
  ampsAt220: number;
  btuPerHour: number;
  computedAmpsAt110: number;
  computedAmpsAt220: number;
  computedBtuPerHour: number;
  provenance: string;
}

export interface BuildRow {
  id: string;
  name: string;
  servers: number;
  downGbps: number;
  uplinkGbps: number;
  oversub: number;
  rackUplinkGbps: number;
  serverGbpsAvailable: number;
  note: string;
  confirmed: boolean;
}

export interface Arithmetic {
  buildId: string;
  sfp28Ports: number;
  sfp28Gbps: number;
  qsfp28Ports: number;
  qsfp28Gbps: number;
  servers: number;
  vltiOn: "100g" | "25g" | "none";
  vltiPorts: number;
  downGbps: number;
  uplinkGbpsAlone: number;
  uplinkGbpsPaired: number;
  oversubAlone: number;
  oversubPaired: number;
  portSumGbps: number;
  publishedCapacityGbps: number;
  lineRateMpps: number;
  forwardingFigures: ForwardingFigure[];
  bufferMb: number;
  bufferPerPortMb: number;
  bufferPerPortMs: number;
  uplinkBurstFillUs: number;
  latencyNs: number;
  power: PowerBand;
  builds: BuildRow[];
}

// GET /api/scenarios: another build of the rack.
export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  oversub: number;
  serversDownAtReload: number;
  confirmed: boolean;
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
