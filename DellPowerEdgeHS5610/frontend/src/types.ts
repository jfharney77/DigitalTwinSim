import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge HS5610 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "cpu"
  | "dimm"
  | "storage"
  | "boot"
  | "network"
  | "riser"
  | "management"
  | "fan"
  | "power"
  | "rail"
  | "airflow";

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

export type ServicePhase = "install" | "running" | "service" | "restored";
export type Build = "rear-io" | "cold-aisle";
export type Where = "cold" | "hot" | "away";

export interface BuildState {
  build: Build;
  action: string;
  techLocation: Where;
  hotAisleEntries: number;
  hotAisleMinutes: number;
  powerCordsTouched: number;
  serverPowered: boolean;
  serverPosition: "racked" | "slid-out";
  exhaustC: number;
  techAirC: number;
  dellDocumented: boolean;
}

export interface ServiceState {
  step: number;
  phase: ServicePhase;
  label: string;
  description: string;
  activeRegions: string[];
  rear: BuildState;
  cold: BuildState;
  inletC: number;
  hotAisleFloorC: number;
  entriesSaved: number;
  rearEntries: number;
  coldEntries: number;
  rearExhaustC: number;
  cycleCost: number;
}

export interface ConfigCheck {
  id: string;
  build: Build;
  cma: boolean;
  rearCableWithoutBlindMate: boolean;
  allowed: boolean;
  reason: string;
  source: string;
}

export interface EnergyBalance {
  inletC: number;
  powerW: number;
  airflowCfm: number;
  airflowM3S: number;
  rhoCp: number;
  riseK: number;
  exhaustC: number;
}

export interface ServiceResponse {
  trace: ServiceState[];
  viz?: Viz | null;
  checks: ConfigCheck[];
  balance: EnergyBalance | null;
  introTitle: string;
  intro: string;
}

// The psu-fails scenario: GET /api/service?scenario=psu-fails.
export type PolicyId = "rear" | "walk" | "stay";

export interface PsuSide extends BuildState {
  downtimeMinutes: number;
}

export interface PsuState {
  step: number;
  phase: ServicePhase;
  label: string;
  description: string;
  activeRegions: string[];
  rear: PsuSide;
  walk: PsuSide;
  stay: PsuSide;
  inletC: number;
  hotAisleFloorC: number;
  cycleCost: number;
}

export interface PolicyCost {
  id: PolicyId;
  name: string;
  dimmEntries: number;
  dimmDowntimeMinutes: number;
  psuEntries: number;
  psuDowntimeMinutes: number;
}

export interface PsuResponse {
  scenario: "psu-fails";
  trace: PsuState[];
  viz?: Viz | null;
  policies: PolicyCost[];
  assumptions: string[];
  introTitle: string;
  intro: string;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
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
