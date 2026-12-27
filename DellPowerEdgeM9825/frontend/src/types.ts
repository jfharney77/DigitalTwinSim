import type { FlowPathData } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
// Wire types for the M9825 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "cpu"
  | "memory"
  | "io"
  | "coldplate"
  | "manifold"
  | "door"
  | "cdu"
  | "facility"
  | "power"
  | "management";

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
  // Where coolant, power or data travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PowerOnPhase =
  | "off"
  | "fill"
  | "verify"
  | "power"
  | "wave"
  | "post"
  | "boot"
  | "fabric"
  | "load"
  | "steady";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  itWatts: number;
  // Heat into the cold plates: CPU heat only.
  liquidWatts: number;
  // Heat left in air and carried to the rear door.
  // liquidWatts + airWatts === itWatts on every step.
  airWatts: number;
  // Usable shelf watts with one shelf in reserve (N+1).
  shelfCapacityWatts: number;
  shelfHeadroomWatts: number;
  flowLpm: number;
  coolantRiseC: number;
  socketsPowered: number;
  // The hero counter, and the bound it never exceeds.
  coresOnline: number;
  coresSupported: number;
  fabricUp: boolean;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface PowerOnResponse {
  trace: PowerOnState[];
  viz?: Viz | null;
  // Leveled landing prose for the Power-on page (backend/app/anatomy.py).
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

// Which limit binds, and by how much (backend/app/margins.py).
export interface MarginRow {
  id: "slots" | "power" | "coolant" | "air";
  label: string;
  nodes: number;
  capacityWatts: number | null;
  demandWatts: number | null;
  marginPercent: number | null;
  bindsAboveSocketWatts: number | null;
  bindsBelowFlowLpm: number | null;
  binding: boolean;
  counted: boolean;
  source: SourceLink | null;
}

export interface MarginResponse {
  socketWatts: number;
  flowLpm: number;
  shelvesOn: number;
  rows: MarginRow[];
  binding: "slots" | "power" | "coolant";
  coresSupported: number;
  coolantRiseC: number;
  maxCoolantRiseC: number;
}

export interface ShelfLossRow {
  shelvesOn: number;
  nodesReserveHeld: number;
  coresReserveHeld: number;
  nodesReserveSpent: number;
  coresReserveSpent: number;
}

export interface MarginsPage {
  current: MarginResponse;
  socketSweep: MarginResponse[];
  shelfLoss: ShelfLossRow[];
  notes: string[];
}

// What a partly used rack draws (backend/app/packing.py).
export interface PackingRow {
  id: "spread" | "packed-idle" | "packed-off";
  label: string;
  nodesOn: number;
  nodesOff: number;
  itWatts: number;
  liquidWatts: number;
  airWatts: number;
  percentOfFull: number;
  coolantRiseC: number;
  coresReady: number;
  restoreMinutes: number;
}

export interface PackingResponse {
  busy: number;
  rows: PackingRow[];
  fullWatts: number;
  idleWatts: number;
  idlePercent: number;
  savingWatts: number;
}

export interface PackingPage {
  current: PackingResponse;
  notes: string[];
}
