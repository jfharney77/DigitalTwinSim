import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R670 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "cpu"
  | "dimm"
  | "storage"
  | "riser"
  | "network"
  | "link"
  | "management"
  | "fan"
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

export type LanePhase =
  | "pick-chassis"
  | "pick-riser"
  | "pick-cpus"
  | "map-lanes"
  | "verdict"
  | "run-read"
  | "add-second-nic"
  | "stripe-both"
  | "done";

export type Placement = "striped" | "aligned" | "local";

export type Basis = "sourced" | "third-party" | "illustrative" | "unpublished";

export interface Device {
  id: string;
  kind: "nvme" | "slot" | "ocp";
  label: string;
  lanes: number;
  socket: number | null;
  socketBasis: Basis;
  lanesBasis: Basis;
  assumedSocket: number;
}

export interface SocketLoad {
  socket: number;
  supply: number;
  demandKnown: number;
  demand: number;
  spare: number;
}

export interface LaneState {
  step: number;
  phase: LanePhase;
  label: string;
  description: string;
  activeRegions: string[];
  chassis: string;
  riser: string;
  socketsFitted: number;
  drives: number;
  devices: Device[];
  loads: SocketLoad[];
  lanesSupply: number;
  lanesDemand: number;
  lanesSpare: number;
  buildable: boolean;
  darkDevices: string[];
  nics: number;
  driveCeilingGbps: number;
  networkCeilingGbps: number;
  servedGbps: number;
  crossSocketGbps: number;
  crossSocketPercent: number;
  driveToNetworkRatio: number;
  placement: Placement | null;
  idleDrives: string[];
  cycleCost: number;
}

export interface LaneResponse {
  trace: LaneState[];
  viz?: Viz | null;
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
