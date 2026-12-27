import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerSwitch E3200-ON visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "ports"
  | "uplink"
  | "poe"
  | "asic"
  | "cpu"
  | "mgmt"
  | "cooling"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ChassisRegion {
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

export interface ChassisAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ChassisRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type BootPhase =
  | "off"
  | "standby"
  | "poweron"
  | "onie"
  | "nos"
  | "dataplane"
  | "ports"
  | "forwarding";

export interface BootState {
  step: number;
  phase: BootPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  fanPercent: number;
  dataRateGbps: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Present only in the poe-plan scenario, once PoE is delivered.
  pdTotalW?: number | null;
  cableTotalW?: number | null;
  bundleCoreC?: number | null;
  cableNote?: string | null;
  // Present only in the wifi-edge scenario, on the forwarding steps.
  apGoodputMbps?: number | null;
  apPortGbe?: number | null;
  wifiNote?: string | null;
  // Present only in the reload scenario.
  devicesPowered?: number | null;
  devicesUp?: number | null;
  deviceDarkSeconds?: number | null;
}

export interface DeviceGroup {
  kind: "ap" | "camera" | "phone" | "small";
  label: string;
  count: number;
  bootSeconds: number;
  darkSeconds: number;
}

export interface BootResponse {
  trace: BootState[];
  // Optional drawing declarations (backend/app/viz.py).
  viz?: Viz | null;
  // The reload scenario only.
  devices?: DeviceGroup[];
  assumption?: string;
  planner?: string;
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

// --- PoE planner and lab (backend/app/poe.py, twinkit/poe.py, twinkit/labs.py)

export type PoeClass = 4 | 6 | 8;

export interface PortGroup {
  count: number;
  requestedClass: PoeClass;
  cableM: number;
}

export interface PoeRequest {
  groups: PortGroup[];
  bundles: number;
  ambientC: number;
  ratingC: number;
  internalPsus: number;
  shelfPsus: number;
  reading: "hot" | "cold";
}

export interface PortPlan {
  port: number;
  requestedClass: number;
  grantedClass: number;
  cableM: number;
  bundle: string;
  currentA: number;
  pseW: number;
  pdW: number;
  cableLossW: number;
  limitedBy: "" | "budget" | "bundle" | "current";
}

export interface BundleState {
  id: string;
  cables: number;
  ambientC: number;
  coreC: number;
  coreCLow: number;
  coreCHigh: number | null;
  ratingC: number;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  text: string;
}

export interface PoeReport {
  request: PoeRequest;
  plan: {
    reading: string;
    budgetW: number;
    pseTotalW: number;
    pdTotalW: number;
    cableTotalW: number;
    ports: PortPlan[];
    bundles: BundleState[];
  };
  supplyW: number;
  switchW: number;
  budgetClass8Ports: number;
  budgetClass6Ports: number;
  largestBundleClass8: number | null;
  largestBundleClass6: number | null;
  notes: string[];
}

export interface PoePage {
  report: PoeReport;
  presets: { id: string; title: string; request: PoeRequest }[];
}

export interface LabCriterion {
  id: string;
  label: string;
  explainId: string;
  equation: string;
  why: string;
}

export interface Lab {
  id: string;
  title: string;
  difficulty: number;
  goal: { statement: string; constraints: string[]; deliveredWork: string };
  criteria: LabCriterion[];
  hints: string[];
  start: PoeRequest;
}

export interface LabResult {
  labId: string;
  passed: boolean;
  score: number;
  verdict: string;
  criteria: (LabCriterion & {
    passed: boolean;
    measured: number;
    op: string;
    threshold: number;
    unit: string;
  })[];
  objective: {
    label: string;
    measured: number;
    par: number;
    unit: string;
    fraction: number;
  } | null;
  metrics: Record<string, number>;
}

// --- Wi-Fi access-point planner (DCI-338; backend/app/wifi_edge.py) ---------

export interface WifiRequest {
  radiusM: number;
  clients: number;
  window: 64 | 256 | 1024;
  fairness: "frame" | "airtime";
  portGbe: 2.5 | 5 | 10;
  q: number;
  rho: number;
  rearUplinks: boolean;
  seed: number;
}

export interface WifiRing {
  mcs: number | null;
  innerM: number;
  outerM: number;
  sharePct: number;
  rateMbps: number;
}

export interface WifiRadio {
  bandGhz: number;
  widthMhz: number;
  frameMbps: number;
  airtimeMbps: number;
  edgeSnrDb: number;
  edgeMcs: number | null;
  rings: WifiRing[];
  clients: { xM: number; yM: number; mcs: number | null }[];
}

export interface WifiPort {
  portGbe: number;
  ipGoodputGbps: number;
  fits: boolean;
  headroomPct: number;
  layoutsOverPct: number;
}

export interface WifiUplink {
  capacityGbps: number;
  ipGoodputGbps: number;
  peakGbps: number;
  allPeakingGbps: number;
  kMax: number;
  pOverflow: number;
  pOverflowIndependent: number;
  meanPeaking: number;
}

export interface WifiReport {
  request: WifiRequest;
  radios: WifiRadio[];
  apFrameMbps: number;
  apAirtimeMbps: number;
  apMbps: number;
  ports: WifiPort[];
  smallestPortGbe: number;
  uplink: WifiUplink;
  overflowByQ: { q: number; pOverflow: number }[];
  sweep: { pathExp: number; window: number; apMbps: number; smallestPortGbe: number }[];
  preambleLowMbps: number;
  preambleHighMbps: number;
}

export interface WifiPage {
  report: WifiReport;
  presets: { id: string; title: string; request: WifiRequest }[];
  contention: { stations: number; collisionP: number; goodputMbps: number; shareOfPhy: number }[];
  windows: { window: number; mpdus: number; efficiency: number }[];
  slowClient: {
    fastClients: number;
    frameMbps: number;
    airtimeMbps: number;
    penaltyPct: number;
    slowestAirSharePct: number;
    slowestBitSharePct: number;
  };
  explains: Explain[];
  notes: string[];
  sources: { label: string; url: string }[];
}
