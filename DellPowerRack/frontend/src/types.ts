import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerRack visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "dock"
  | "power"
  | "management"
  | "compute"
  | "switch"
  | "storage"
  | "cabling"
  | "cdu"
  | "air"
  | "sitepower"
  | "sitenetwork"
  | "facility";

export type RackId = "compute" | "network" | "storage";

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
  // Which rack the region belongs to; null for the site's own services.
  rack: RackId | null;
  photo: Photo | null;
}

export interface Connection {
  id: string;
  source: string;
  target: string;
  medium: "power" | "coolant" | "data" | "management";
  // internal: both ends in one rack. site: a site service landing at a dock.
  scope: "internal" | "site";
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
  connections: Connection[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type DeliveryPhase =
  | "order"
  | "integrate"
  | "burnin"
  | "ship"
  | "position"
  | "power"
  | "coolant"
  | "uplinks"
  | "verify"
  | "online";

export interface DeliveryState {
  step: number;
  phase: DeliveryPhase;
  label: string;
  description: string;
  activeRegions: string[];
  location: "factory" | "transit" | "site";
  // Ids of every connection made so far, from the engine's ledger.
  madeConnections: string[];
  connectionsMadeAtFactory: number;
  connectionsMadeOnSite: number;
  // Exists to be zero: counted from the ledger, not written down.
  inRackConnectionsMadeOnSite: number;
  siteConnectionsRemaining: number;
  racksValidated: number;
  racksOnline: number;
  switchingTbps: number;
  siteHours: number;
  elapsedHours: number;
  cycleCost: number;
}

export interface DeliveryResponse {
  trace: DeliveryState[];
  viz?: Viz | null;
  // Leveled landing prose for the Delivery page (backend/app/anatomy.py).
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

export interface FactoryRow {
  ratePerWeek: number;
  testBusyPercent: number;
  integrationBusyPercent: number;
  stationWaitHours: number | null;
  integrationWaitHours: number | null;
  testWaitHours: number | null;
  leadTimeHours: number | null;
  method: string;
}

export interface Factory {
  ratePerWeek: number;
  testBays: number;
  retestPercent: number;
  arrivals: string;
  stages: { id: string; label: string; hours: number }[];
  meanTestHours: number;
  integrationBaysNeeded: number;
  testBaysNeeded: number;
  maxRacksPerWeek: number;
  selected: FactoryRow;
  table: FactoryRow[];
  lineNote: string;
  stationNote: string;
  labelsNote: string;
}

export interface FactoryRequest {
  ratePerWeek: number;
  testBays: number;
  retestPct: number;
  arrivals: "random" | "scheduled";
  level: number;
}

// The failure scenario (TI-081): /api/delivery?scenario=loose-in-transit.
export type ScenarioPhase =
  | Exclude<DeliveryPhase, "verify">
  | "verify-fails"
  | "two-online"
  | "reseat"
  | "reverify";

export interface ScenarioState extends Omit<DeliveryState, "phase"> {
  phase: ScenarioPhase;
  heldRacks: RackId[];
  failedConnections: string[];
  remadeConnections: string[];
}

export interface ScenarioClock {
  id: string;
  label: string;
  whatIf: boolean;
  linksTested: number;
  searchHours: number;
  siteHours: number;
  hoursOverClaim: number;
}

export interface ScenarioResponse {
  scenario: string;
  trace: ScenarioState[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
  failedLinkLabel: string;
  claimHours: number;
  clocks: ScenarioClock[];
  clockNote: string;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
}

// What the map and the counters draw: a step of either trace.
export type AnyState = Omit<DeliveryState, "phase"> & {
  phase: DeliveryPhase | ScenarioPhase;
  heldRacks?: RackId[];
  failedConnections?: string[];
  remadeConnections?: string[];
};
