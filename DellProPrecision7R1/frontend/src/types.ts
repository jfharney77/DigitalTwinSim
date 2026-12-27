import type { FlowPathData } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Precision 7 R1 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "display"
  | "input"
  | "client"
  | "ghost"
  | "link"
  | "management"
  | "power"
  | "cooling"
  | "nic"
  | "sender"
  | "gpu"
  | "cpu"
  | "memory"
  | "storage";

export type Zone = "desk" | "network" | "service" | "compute";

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
  // Where coolant, power or data travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type SessionPhase =
  | "racked"
  | "wake"
  | "boot"
  | "connect"
  | "load"
  | "interact"
  | "render"
  | "drop"
  | "resume"
  | "finish"
  | "signout";

export type SessionStatus = "none" | "active" | "disconnected";

export interface SessionState {
  step: number;
  phase: SessionPhase;
  label: string;
  description: string;
  activeRegions: string[];
  hostPowered: boolean;
  linkUp: boolean;
  sessionStatus: SessionStatus;
  usersOnHost: number;
  // The hero counters: zero on every step.
  projectDataAtDeskGb: number;
  workstationWattsAtDesk: number;
  // The same ledgers' other columns: the proof that work happened.
  projectDataInRackGb: number;
  rackWatts: number;
  gpuLoadPercent: number;
  fanPercent: number;
  jobProgressPercent: number;
  deskFrameMb: number;
  pixelsDownMbps: number;
  inputUpKbps: number;
  roundTripMs: number;
  interactivePausedSeconds: number;
  cycleCost: number;
}

export interface SessionResponse {
  trace: SessionState[];
  viz?: Viz | null;
  // One supply's rating (Dell), for the headroom read-out.
  psuWatts: number;
  // Leveled landing prose for the session page (backend/app/anatomy.py).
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

// How many seats a link carries (DCI-225).
export interface SeatMixRow {
  activity: string;
  phase: string;
  rateMbps: number;
  sharePercent: number;
}

export interface SeatLink {
  linkMbps: number;
  name: string;
  usableMbps: number;
  peakSized: number;
  averageSized: number;
  averageSizedOverflow: number;
}

export interface SeatChoice {
  linkMbps: number;
  linkName: string;
  usableMbps: number;
  risk: number;
  seats: number;
  overflowProbability: number;
  histogram: number[];
  uplinkMbps: number;
}

export interface SeatSensitivity {
  linkMbps: number;
  name: string;
  risk: number;
  seatsLow: number;
  seatsHigh: number;
}

export interface SeatsResponse {
  title: string;
  intro: string;
  mix: SeatMixRow[];
  meanMbps: number;
  sdMbps: number;
  peakMbps: number;
  links: SeatLink[];
  risks: number[];
  choices: SeatChoice[];
  chosen: SeatChoice | null;
  sweep: SeatSensitivity[];
  sweepNote: string;
  notes: string[];
}

// How many machines one rack carries (TI-021).
export interface RackFit {
  rackU: number;
  budgetKw: number;
  shareRendering: number;
  redundancy: "single" | "ab";
  wattsOverride: number | null;
  wattsPerMachine: number;
  usableKw: number;
  fitBySpace: number;
  fitByPower: number;
  machines: number;
  binding: "power" | "space" | "both";
  emptyUnits: number;
  heatKw: number;
  btuPerHour: number;
  allRenderingKw: number;
  overBudgetIfAllRender: boolean;
  overnightKw: number;
  machinesAtTheWall: number;
}

export interface RackFitResponse {
  title: string;
  intro: string;
  default: RackFit;
  choices: RackFit[];
  chosen: RackFit | null;
  budgets: { budgetKw: number; name: string }[];
  shares: number[];
  wattChoices: (number | null)[];
  modelWatts: number;
  idleWatts: number;
  captionPower: string;
  captionSpace: string;
  captionBoth: string;
  peakWarning: string;
  overnight: string;
  notes: string[];
}
