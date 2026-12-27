import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dell Pro 14 Premium visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "console"
  | "server"
  | "network"
  | "radio"
  | "wwan"
  | "cpu"
  | "memory"
  | "os"
  | "storage"
  | "panel"
  | "me"
  | "flash"
  | "power"
  | "supply"
  | "battery";

export type Zone = "outside" | "shared" | "host" | "standby";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface BoardRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which part of the picture the region belongs to; the renderer outlines
  // the host band and the always-on band from this field.
  zone: Zone;
  photo: Photo | null;
}

// A management route as an ordered list of region ids (anatomy.py).
export interface ManagementPath {
  id: string;
  kind: "in-band" | "out-of-band";
  label: string;
  hops: string[];
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface LaptopAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: BoardRegion[];
  paths: ManagementPath[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type RepairPhase =
  | "working"
  | "failure"
  | "off"
  | "connect"
  | "poweron"
  | "consent"
  | "unlock"
  | "repair"
  | "reboot"
  | "handback";

export type HostState = "running" | "boot-failed" | "off" | "recovery" | "booting";
export type Channel = "none" | "in-band" | "out-of-band";

export interface RepairState {
  step: number;
  phase: RepairPhase;
  label: string;
  description: string;
  activeRegions: string[];
  hostState: HostState;
  osRunning: boolean;
  onAc: boolean;
  inBandReachable: boolean;
  outOfBandReachable: boolean;
  channel: Channel;
  activePath: string | null;
  osHopsOnPath: number;
  kvmSessionOpen: boolean;
  userActions: number;
  devicesShipped: number;
  shippedWithoutOob: number;
  elapsedMinutes: number;
  durationMinutes: number;
  cycleCost: number;
  // Present only on the encrypted-drive scenarios.
  driveLocked?: boolean;
  recoveryKeySource?: "directory" | "user-printout" | "none";
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
}

export interface RepairResponse {
  trace: RepairState[];
  viz?: Viz | null;
  shipRoundTripDays: number;
  // Leveled landing prose for the repair page (backend/app/anatomy.py).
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

export interface LaptopConfigRow {
  id: string;
  family: "200U" | "200V";
  processor: string;
  memory: string;
  storage: string;
  display: string;
  price: string;
  vproLabel: string | null;
  vpro: boolean;
  rj45: boolean;
  outOfStock: boolean;
  devicesShipped: number;
  badge: string;
}

export interface LaptopModel {
  id: string;
  name: string;
  configs: LaptopConfigRow[];
}

export interface ModelsResponse {
  models: LaptopModel[];
  readDate: string;
  source: string;
  countLine: string;
  notes: string[];
}

export interface FleetRequest {
  n: number;
  technicians: number;
  provisioned: number;
  wifi: number;
  on: number;
  ac: number;
  scriptAc: number;
  deadlineH: number | null;
  repairMinutes: number | null;
  keyEscrowed: number;
}

export interface FleetRow {
  id: "today" | "script";
  label: string;
  ac: number;
  reachableShare: number;
  reachable: number;
  reachableNoKey: number;
  rescued: number;
  shipped: number;
  rounds: number;
  wallMinutes: number;
}

export interface FleetResponse {
  request: FleetRequest;
  rows: FleetRow[];
  rescueMinutes: number;
  outOfBandMinutes: number;
  perTechnician: number | null;
  introTitle: string;
  intro: string;
  takeaway: string;
  caveats: string[];
}
