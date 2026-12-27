// Mirrors backend/app/models.py (camelCase over the wire), by hand.
import type { Viz } from "@twinsim/twin-ui";

export type RegionKind =
  | "soc" | "memory" | "storage" | "wireless" | "io" | "power" | "battery"
  | "display" | "outlet" | "chassis";

export type DayPhase = "browse" | "call" | "read" | "sleep" | "charge" | "full";

export type ChargeMode = "standard" | "express" | "boost";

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
  photo?: Photo | null;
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
  photo?: Photo | null;
}

export interface DaySegment {
  id: string;
  label: string;
  hours: number;
  watts: number;
  estimated: boolean;
}

export interface Cart {
  units: number;
  volts: number;
  breakerA: number;
  continuousFraction: number;
  mode: ChargeMode;
  bankSize: number | null;
}

// One 15-minute step. Watts are step averages except cartPeakW.
export interface ClassroomState {
  step: number;
  phase: DayPhase;
  segment: string;
  label: string;
  description: string;
  activeRegions: string[];
  tH: number;
  plugged: boolean;
  systemWatts: number;
  drawnWh: number;
  packWh: number;
  packPct: number;
  usableWh: number;
  bank: number;
  banks: number;
  unitsCharging: number;
  unitsFull: number;
  unitPackW: number;
  packInW: number;
  cartWallW: number;
  cartPeakW: number;
  cartPeakAmps: number;
  cartLimitW: number;
  breakerW: number;
  adapterLossW: number;
  chargeLossW: number;
  overLimit: boolean;
  overBreaker: boolean;
  boosting: boolean;
  elapsedSeconds: number;
  durationSeconds: number;
  cycleCost: number;
}

export interface Scenario {
  id: string;
  name: string;
  summary: string;
  healthPct: number;
  cart: Cart;
  day: DaySegment[];
}

export interface DaySummary {
  dayWh: number;
  leftWh: number;
  leftPct: number;
  cartPeakW: number;
  cartPeakAmps: number;
  cartLimitW: number;
  breakerW: number;
  minutesOverLimit: number;
  minutesToFull: number;
  wallWh: number;
  storedWh: number;
}

export interface DayResponse {
  trace: ClassroomState[];
  viz?: Viz | null;
  scenario: string;
  batteryWh: number;
  healthPct: number;
  cart: Cart;
  summary: DaySummary;
  introTitle: string;
  intro: string;
  estimateNote: string;
}

export interface HealthRow {
  healthPct: number;
  usableWh: number;
  leftWh: number;
  leftPct: number;
}

export interface ModeRow {
  mode: ChargeMode;
  name: string;
  basis: string;
  dellPoint: string | null;
  packW: number;
  wallW: number;
  adapterOutW: number;
  cartW: number;
  cartAmps: number;
  unitsUnderLimit: number;
  unitsUnderBreaker: number;
  fits: boolean;
}

export interface Finding {
  id: string;
  title: string;
  text: string;
}

export interface CartResponse {
  batteryWh: number;
  adapterW: number;
  chargeEfficiency: number;
  adapterEfficiency: number;
  taperFrom: number;
  taperFloor: number;
  boostUntil: number;
  units: number;
  volts: number;
  breakerA: number;
  continuousFraction: number;
  limitW: number;
  breakerW: number;
  day: DaySegment[];
  dayWh: number;
  health: HealthRow[];
  modes: ModeRow[];
  findings: Finding[];
  estimateNote: string;
  notPublished: string[];
  conflicts: string[];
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
