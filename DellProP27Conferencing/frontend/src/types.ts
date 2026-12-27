import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Pro P 27 conferencing-monitor visualizer. These mirror
// the pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "host"
  | "cable"
  | "videolink"
  | "usblink"
  | "usbup"
  | "videoin"
  | "scaler"
  | "panel"
  | "kvm"
  | "hub"
  | "camera"
  | "capture"
  | "driver"
  | "nic"
  | "ports"
  | "pd"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface DeskRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // "desk", "cable" or "monitor". The renderer outlines the monitor from
  // this field.
  zone: string;
  photo: Photo | null;
}

// A connection between two regions; `path` is what it carries.
export interface Wire {
  a: string;
  b: string;
  path: "all" | "video" | "usb" | "power";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface DeskAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: DeskRegion[];
  wires: Wire[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type DeskPhase =
  | "off"
  | "plug"
  | "enumerate"
  | "join"
  | "shutter"
  | "kvm"
  | "return"
  | "end";

export type HostId = "laptop" | "desktop" | "none";

export interface HostState {
  id: string;
  label: string;
  link: string;
  connected: boolean;
  cables: number;
  hasVideo: boolean;
  hasUsb: boolean;
  devices: string[];
  inCall: boolean;
  chargeWatts: number;
}

export interface DeskState {
  step: number;
  phase: DeskPhase;
  label: string;
  description: string;
  activeRegions: string[];
  laptopPlugged: boolean;
  videoHost: HostId;
  usbHost: HostId;
  devicesOn: Record<string, string>;
  devicesSplit: number;
  cameraInUse: boolean;
  shutterClosed: boolean;
  cameraImage: boolean;
  callActive: boolean;
  callCamera: boolean;
  callMicrophones: boolean;
  callSpeakers: boolean;
  callDevices: number;
  cfCallDevices: number;
  reselectPending: number;
  callDevicesLost: number;
  pdContractWatts: number;
  pdWattsToLaptop: number;
  downstreamWatts: number;
  monitorWatts: number;
  wallWatts: number;
  regionOwners: Record<string, string>;
  hosts: HostState[];
  elapsedMs: number;
  cycleCost: number;
  // Only on a scenario's trace (?scenario=); the default answers carry none.
  laptopNetwork?: LaptopNetwork;
  networkPath?: NetworkPath;
  callState?: "active" | "reconnecting" | "dropped" | "none";
  callDropReason?: string;
}

export type LaptopNetwork = "wifi-fallback" | "wired-only";
export type NetworkPath = "monitor-ethernet" | "wifi" | "none";

export interface NetworkRow {
  laptopNetwork: LaptopNetwork;
  label: string;
  networkPathAfterSwitch: NetworkPath;
  callStateAfterSwitch: string;
  devicesLost: number;
  callLost: boolean;
  whatHappens: string;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  callSurvivesSwitch: boolean;
  devicesLost: number;
}

export interface DeskResponse {
  trace: DeskState[];
  viz?: Viz | null;
  pdWatts: number;
  maxWallWatts: number;
  operatingWatts: number;
  standbyWatts: number;
  devices: string[];
  introTitle: string;
  intro: string;
  // Only on a scenario's answer.
  scenario?: string;
  comparison?: NetworkRow[];
  fix?: string;
}

export interface CatalogOption {
  id: string;
  name: string;
  summary: string;
  details: string;
  source: string;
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

// GET /api/room (DCI-255).
export interface TailResult {
  tailMs: number;
  taps: number;
  decayDb: number;
  residualEchoDb: number;
}

export interface RoomResult {
  id: string;
  label: string;
  lengthM: number;
  widthM: number;
  heightM: number;
  volumeM3: number;
  surfaceM2: number;
  alpha: number;
  absorptionM2: number;
  sabineSeconds: number;
  eyringSeconds: number;
  tailForTargetMs: number;
  tapsForTarget: number;
  tails: TailResult[];
}

export interface RoomResponse {
  targetDb: number;
  sampleRateHz: number;
  defaultTailMs: number;
  rooms: RoomResult[];
  intro: string;
  caveat: string;
}
