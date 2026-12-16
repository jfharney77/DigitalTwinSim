import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Rugged 14 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "battery"
  | "latch"
  | "bus"
  | "selector"
  | "charger"
  | "cpu"
  | "memory"
  | "storage"
  | "display"
  | "radio";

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
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type ShiftPhase =
  | "seated"
  | "boot"
  | "work"
  | "handover"
  | "pull"
  | "insert"
  | "carry"
  | "secondswap"
  | "end";

export type Bay = "left" | "right" | "none";

export interface ShiftState {
  step: number;
  phase: ShiftPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerInterruptions: number;
  batteriesPresent: number;
  swapsCompleted: number;
  supplyingBay: Bay;
  leftBayPack: string | null;
  rightBayPack: string | null;
  leftBayWh: number;
  rightBayWh: number;
  leftBayDrawnWh: number;
  rightBayDrawnWh: number;
  unservedWh: number;
  computeWatts: number;
  displayWatts: number;
  radioWatts: number;
  systemWatts: number;
  deliveredWhTotal: number;
  supplyingHours: number;
  elapsedSeconds: number;
  durationSeconds: number;
  cycleCost: number;
}

export interface ShiftResponse {
  trace: ShiftState[];
  viz?: Viz | null;
  packWhFull: number;
  installedWhAtStart: number;
  handoverWh: number;
  // Leveled landing prose for the shift page (backend/app/anatomy.py).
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

// Another build (DCI-217) and the cold shift (DCI-218).
export interface BuildFact {
  label: string;
  value: string;
  provenance: "Dell" | "reported" | "estimate" | "illustrative";
  url: string | null;
  read: string | null;
}

export interface BuildShiftResponse extends ShiftResponse {
  model: string;
  secondBay: string;
  panelLabel: string;
  powerLostAtSeconds: number | null;
  unservedWhTotal: number;
  facts: BuildFact[];
}

export interface ColdShiftState extends ShiftState {
  leftBayTempC: number | null;
  rightBayTempC: number | null;
  leftBayAvailW: number | null;
  rightBayAvailW: number | null;
  powered: boolean;
  offSeconds: number;
  chargeNote: string;
}

export interface ColdCase {
  id: string;
  label: string;
  powerInterruptions: number;
  powerLostAtSeconds: number | null;
  deliveredWh: number;
  unservedWh: number;
  offSeconds: number;
}

export interface ColdShiftResponse extends ShiftResponse {
  trace: ColdShiftState[];
  model: string;
  spare: string;
  bootWatts: number;
  bootThresholdC: number;
  cases: ColdCase[];
  caveats: string[];
  provenance: BuildFact[];
}

// The spare pool (TI-023), GET or POST /api/pool.
export interface PoolInputs {
  laptops: number;
  shifts: number;
  bays: number;
  packs: number;
  chargeH: number;
  outdoorW: number;
  cabW: number;
}

export interface PoolPack {
  id: number;
  where: "laptop" | "shelf" | "queue" | "bay";
  holder: number | null;
  percent: number;
}

export interface PoolFrame {
  hour: number;
  onShift: boolean;
  packs: PoolPack[];
  darkLaptops: number[];
}

export interface PoolTracePull {
  pack: string;
  atSeconds: number;
  whLeft: number;
  socPercent: number;
}

export interface PoolResponse {
  inputs: PoolInputs;
  introTitle: string;
  intro: string;
  outcome: "steady" | "on_stock" | "short";
  verdict: string;
  assumptions: string[];
  days: number;
  shiftHours: number;
  shiftWh: number;
  dailyWh: number;
  fullPacksPerDay: number;
  bayWhPerDay: number;
  laptopsPerBay: number;
  bayBound: number;
  baysNeededAtLeast: number;
  minBays: number | null;
  minPacks: number | null;
  firstNoFullSeconds: number | null;
  firstDarkSeconds: number | null;
  swaps: number;
  chargeSessions: number;
  peakPacksChargingOrWaiting: number;
  cyclesPerPackPerYear: number;
  unservedWh: number;
  tracePulls: PoolTracePull[];
  frames: PoolFrame[];
}
