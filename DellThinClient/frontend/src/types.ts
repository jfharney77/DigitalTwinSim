import type { Viz } from "@twinsim/twin-ui";
// Wire types for the thin-client visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "display"
  | "input"
  | "os"
  | "soc"
  | "flash"
  | "trust"
  | "link"
  | "wms"
  | "identity"
  | "broker"
  | "gateway"
  | "desktop"
  | "host"
  | "userdata"
  | "cloud";

export type Zone = "endpoint" | "network" | "control" | "datacentre" | "service";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface StackRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which side of the link the region is on; the renderer outlines each
  // zone from this field.
  zone: Zone;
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

export interface StackAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: StackRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type SessionPhase =
  | "off"
  | "boot"
  | "checkin"
  | "signin"
  | "connect"
  | "work"
  | "drop"
  | "resume"
  | "powerloss"
  | "empty"
  // The call scenarios only.
  | "invite"
  | "call"
  | "end";

export type SessionStatus = "none" | "active" | "disconnected";

export interface SessionState {
  step: number;
  phase: SessionPhase;
  label: string;
  description: string;
  activeRegions: string[];
  devicePowered: boolean;
  linkUp: boolean;
  sessionStatus: SessionStatus;
  // The hero counter: zero on every step.
  userDataOnDeviceMb: number;
  sessionDataMb: number;
  filesSaved: number;
  unsavedKeystrokesHeld: number;
  deviceConfigKb: number;
  framesInRamMb: number;
  pixelsDownMbps: number;
  inputUpKbps: number;
  roundTripMs: number;
  workPausedSeconds: number;
  cycleCost: number;
  // The drop step only: which broker timer the outage falls within.
  dropBand: DropBand | null;
  // Call steps only; absent otherwise.
  cameraUplinkMbps?: number;
  mediaDownMbps?: number;
  linkMbps?: number;
  mediaPath?: string[];
  endpointCpuPct?: number;
  desktopCpuCores?: number;
}

export type ScenarioId = "session" | "call-offloaded" | "call-not-offloaded";

export interface ScenarioInfo {
  id: ScenarioId;
  name: string;
  summary: string;
}

export interface CallTable {
  cameraRawMbps: number;
  displayVideoMbps: number;
  basePowerW: number;
  sustainedBudgetW: number;
  budgetBox: string;
  rows: {
    id: ScenarioId;
    name: string;
    linkMbps: number;
    desktopCpuCores: number;
    endpointCpuPct: number;
  }[];
  note: string;
}

export interface SessionResponse {
  trace: SessionState[];
  deviceConfigKb: number;
  // Leveled landing prose for the session page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Optional drawing declarations (backend/app/viz.py).
  viz?: Viz | null;
  // Call scenarios only.
  scenario?: ScenarioId;
  callTable?: CallTable;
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

// --- link drops against the broker's timers (backend/app/drops_panel.py) ----

export type DropBand = "hold" | "auto" | "signin" | "lost";

export interface DropTimer {
  valueS: number | null; // null: never
  status: "read" | "to-confirm" | "estimate";
  source: string;
  url: string | null;
}

export interface DropBroker {
  id: string;
  name: string;
  hold: DropTimer;
  autoReconnect: DropTimer;
  logoff: DropTimer;
  bandLabels: Record<DropBand, string>;
  note: string;
}

export interface DropCase {
  broker: string;
  holdS: number;
  medianS: number;
  holdShare: number;
  autoShare: number;
  signinShare: number;
  lostShare: number;
  meanOutageS: number;
  meanPauseS: number;
}

export interface DropsResponse {
  brokers: DropBroker[];
  cases: DropCase[];
  holdStopsS: number[];
  medianStopsS: number[];
  densities: { medianS: number; points: { s: number; d: number }[] }[];
  sigmaLn: number;
  reconnectS: number;
  signinS: number;
  traceOutageS: number;
  defaultMedianS: number;
  condition: string;
  illustration: string;
}

// --- how far away the desktop can be (backend/app/latency_panel.py) ---------

export interface LatencyBudget {
  id: string;
  ms: number;
  jitterMs: number;
  label: string;
  basis: string;
  url: string | null;
}

export interface LatencyResponse {
  parts: { id: string; label: string; ms: number; why: string }[];
  frameRates: number[];
  defaultFps: number;
  fibreMsPerKm: number;
  routeFactor: number;
  jitterMs: number;
  traceRttMs: number;
  defaultDistanceKm: number;
  budgets: LatencyBudget[];
  reach: { budget: string; fps: number; fixedMs: number; networkMs: number; fibreKm: number; reachKm: number }[];
  frameRateCostKm: number;
  vendorFrameRates: { vendor: string; fps: number | null; says: string; url: string | null }[];
  microsoftNetworkRttMs: number;
  microsoftReachKm: number;
  microsoftUrl: string;
  worked: {
    distanceKm: number;
    slowFps: number;
    fastFps: number;
    rttSlowMs: number;
    rttFastMs: number;
    savedMs: number;
    sameAsKm: number;
    answer: string;
  };
  finding: string;
  defaultsNote: string;
  caveat: string;
}

// --- the fanless box (backend/app/thermal.py) -------------------------------

export type Mount = "flat" | "vertical" | "behind-monitor";

export interface ThermalProfile {
  id: string;
  label: string;
  vented: boolean;
  sweep: { powerW: number; hotspotC: number; junctionC: number }[];
  maxPowerTouchW: number;
  maxPowerJunctionW: number;
  binding: "touch" | "junction";
  burstToTouchS: number | null;
}

export interface ShellSpread {
  id: string;
  label: string;
  lengthMm: number;
  efficiencyPct: number;
  riseAtBaseK: number;
  points: { rMm: number; ratio: number }[];
}

export interface ThermalResponse {
  roomC: number;
  mount: Mount;
  effectiveRoomC: number;
  touchLimitC: number;
  junctionLimitC: number;
  basePowerW: number;
  burstPowerW: number;
  profiles: ThermalProfile[];
  spreading: ShellSpread[];
  spreadingH: number;
  inputs: { name: string; value: string; status: string; url: string | null }[];
  finding: string;
  unknown: string;
  conservative: string;
}

// --- the graded lab (DCI-289) ---------------------------------------------------

export interface Explain {
  id: string;
  title: string;
  equation: string;
  explanation: string;
}

// The reach panel's inputs as one body: backend LatencyLabInputs.
export interface LatencyLabInputs {
  distanceKm: number;
  fps: number;
  inputMs: number;
  renderMs: number;
  encodeMs: number;
  decodeMs: number;
  jitterMs: number;
  routeFactor: number;
}
