import type { FlowPathData } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
// Wire types for the XE9685L visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "gpu"
  | "nvswitch"
  | "cpu"
  | "memory"
  | "board"
  | "network"
  | "storage"
  | "coolant"
  | "airflow"
  | "power"
  | "management";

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
  // Where coolant, power or data travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PowerOnPhase =
  | "off"
  | "coolant"
  | "standby"
  | "post"
  | "gpuinit"
  | "fuse"
  | "fabric"
  | "load"
  | "feed-lost"
  | "capped"
  | "feed-restored";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  // The heat ledger: liquidWatts + airWatts === powerWatts on every step.
  liquidWatts: number;
  airWatts: number;
  liquidSharePercent: number;
  coolantLpm: number;
  coolantRiseC: number;
  fanPercent: number;
  gpusInDomain: number;
  nicsUp: number;
  elapsedSeconds: number;
  cycleCost: number;
}

// A step of the feed-lost scenario (backend/app/feed.py).
export interface FeedState extends PowerOnState {
  feedsUp: number;
  psusLive: number;
  supplyCapacityWatts: number;
  supplyOutputWatts: number;
  shortfallWatts: number;
  gpuWattsEach: number;
}

export interface FeedRack {
  servers: number;
  fullWatts: number;
  cappedWatts: number;
  cappedOutputWatts: number;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
}

// One IR5000 rack at Dell's 96 GPUs, as arithmetic on the full-load step.
export interface RackArithmetic {
  gpusPerServer: number;
  gpusPerRack: number;
  serversPerRack: number;
  serverRackUnits: number;
  rackUnitsOfServers: number;
  rackWatts: number;
  rackLiquidWatts: number;
  rackAirWatts: number;
  airCooledServerRackUnits: number;
  airCooledServersInSameUnits: number;
  airCooledGpusInSameUnits: number;
}

export interface PowerOnResponse {
  trace: PowerOnState[];
  viz?: Viz | null;
  rack: RackArithmetic | null;
  // Leveled landing prose for the Power-on page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Only on a feed-lost response.
  feedRack?: FeedRack;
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

// The heat split against GPU load (backend/app/sweep.py).
export interface SharePoint {
  utilisation: number;
  powerWatts: number;
  liquidWatts: number;
  airWatts: number;
  liquidSharePercent: number;
  coolantRiseC: number;
  rackAirKw: number;
  rackLiquidKw: number;
}

export interface SweepResponse {
  straight: SharePoint[];
  cube: SharePoint[];
  dellCapturePercent: number;
  gpusPerRack: number;
  serversPerRack: number;
  notes: string[];
}

// How warm the coolant can be (DCI-383, backend/app/supply.py).
export interface SupplyPlate {
  inletC: number;
  clock: number;
  dieC: number | null;
  gpuWatts: number | null;
  leakageWatts: number | null;
  loopGain: number | null;
  amplification: number | null;
  blindDieC: number;
  state: "full" | "throttled" | "over-limit" | "runaway";
  limitedBy: "none" | "temperature" | "power cap" | "runaway";
}
export interface SupplyLimits {
  rEffKPerW: number;
  capacityWPerK: number;
  leakStarW: number;
  tStarC: number;
  fullClockLimitC: number;
  runawaySupplyC: number;
  floorLimitC: number;
  blindLimitC: number;
}
export interface SupplyCurvePoint {
  supplyC: number;
  clock: number;
  firstClock: number;
  dieC: number | null;
  gpuWatts: number | null;
  state: string;
}
export interface SupplyFoulingRow {
  foul: number;
  rEffKPerW: number;
  leakStarW: number;
  tStarC: number;
  runawaySupplyC: number;
  fullClockLimitC: number;
}
export interface SupplyLayoutRow {
  id: string;
  label: string;
  platesPerPath: number;
  pathFlowLpm: number;
  fullClockLimitC: number;
  runawaySupplyC: number;
}
export interface SupplySensitivityRow {
  id: string;
  label: string;
  fullClockLimitC: number;
  runawaySupplyC: number;
}
export interface SupplyConstant {
  id: string;
  label: string;
  value: string;
  basis: string;
  note: string;
}
export interface SupplyReference {
  id: string;
  temperatureC: number;
  label: string;
  note: string;
  basis: string;
}
export interface SupplyResponse {
  title: string;
  supplyC: number;
  foul: number;
  layout: string;
  cap: boolean;
  plates: SupplyPlate[];
  limits: SupplyLimits;
  curve: SupplyCurvePoint[];
  fouling: SupplyFoulingRow[];
  layouts: SupplyLayoutRow[];
  sensitivity: SupplySensitivityRow[];
  constants: SupplyConstant[];
  references: SupplyReference[];
  notes: string[];
}
