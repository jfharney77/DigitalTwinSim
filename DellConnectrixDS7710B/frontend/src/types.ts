import type { Viz } from "@twinsim/twin-ui";
// Wire types for the DS-7710B two-fabric visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "host"
  | "switch"
  | "power"
  | "license"
  | "ghost"
  | "storage";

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
  | "boot"
  | "login"
  | "zoning"
  | "io"
  | "grow"
  | "pod"
  | "io2"
  | "unitfail"
  | "hostdown"
  | "zonefix"
  | "failover"
  | "steady";

export interface FabricState {
  step: number;
  phase: FabricPhase;
  label: string;
  description: string;
  activeRegions: string[];
  switchesUp: string[];
  portsLicensed: number;
  portsCabled: number;
  podKits: number;
  podNeeded: number;
  onlinePortsA: number[];
  onlinePortsB: number[];
  logins: number;
  zonesA: number;
  zonesB: number;
  hostsInService: number;
  hostsWaiting: number;
  pathsUp: number;
  minPathsPerLun: number;
  hostsWithoutAPath: number;
  hostsWithoutAPathOneSwitch: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Failure scenarios only (backend/app/scenarios.py).
  zonesConfiguredA?: number;
  zonesConfiguredB?: number;
  pathChecks?: PathCheck[];
}

export type PathStatus = "path" | "switch-down" | "none";

export interface PathCheck {
  host: string;
  fabricA: PathStatus;
  fabricB: PathStatus;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  hostsWithoutAPathAtUnitFailure: number;
}

export interface PortAssignment {
  device: string;
  port: number;
}

export interface BuildOutcome {
  build: "one-switch" | "two-fabric" | "isl";
  switches: number;
  portsLostPerHost: number;
  pathsLeftPerLun: number;
  hostsWithoutAPathOnSwitchFailure: number;
  hostsWithoutAPathOnFabricEvent: number;
}

export interface Arithmetic {
  basePorts: number;
  maxPorts: number;
  kitPorts: number;
  speedsGbps: number[];
  lineRatesGbps: number[];
  hosts: number;
  arrays: number;
  portMap: PortAssignment[];
  builds: BuildOutcome[];
}

export interface FabricResponse {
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
