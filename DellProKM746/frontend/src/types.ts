import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dell Pro 7 Rechargeable Compact Keyboard and Mouse
// (KM746) twin. These mirror the pydantic models in backend/app/models.py,
// which serialize snake_case → camelCase.

export type RegionKind =
  | "adapter"
  | "dcin"
  | "charger"
  | "store"
  | "loss"
  | "dcdc"
  | "input"
  | "soc"
  | "radio"
  | "client"
  | "peripheral";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface KmRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which part of the picture the region is in: "supply", "keyboard" or
  // "desk". The renderer outlines the keyboard from this field.
  zone: string;
  photo: Photo | null;
}

// One drawn connection between two regions, by region id, from a to b.
export interface MapLink {
  a: string;
  b: string;
  kind: "charge" | "discharge" | "power" | "leak" | "radio";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface KmAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: KmRegion[];
  links: MapLink[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type CellPhase =
  | "full"
  | "typing"
  | "cutoff"
  | "turbo"
  | "day"
  | "drawer"
  | "no-turbo"
  | "recharge";

export type CellMode = "in-use" | "off" | "charging" | "stored";

export interface CellState {
  step: number;
  phase: CellPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // The regions energy is moving through at this step.
  flowRegions: string[];
  mode: CellMode;
  powered: boolean;
  cellV: number;
  // storedJ = usableJ + belowCutoffJ on every step.
  storedJ: number;
  usableJ: number;
  belowCutoffJ: number;
  daysLeft: number;
  secondsToCutoff: number;
  stepChargeS: number;
  stepAddedJ: number;
  stepUsableAddedJ: number;
  // energyInJ = deliveredJ + converterLossJ + leakedJ + usableJ + belowCutoffJ.
  startJ: number;
  chargedJ: number;
  energyInJ: number;
  deliveredJ: number;
  converterLossJ: number;
  leakedJ: number;
  unaccountedJ: number;
  day: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface CellFigures {
  capacitanceF: number;
  vMax: number;
  vCut: number;
  usableFullJ: number;
  usableFullWh: number;
  belowCutoffFullJ: number;
  loadUw: number;
  boostEta: number;
  leakKohm: number;
  chargerW: number;
  chargerLimitA: number;
  dayJ: number;
}

export interface ChargeResponse {
  trace: CellState[];
  viz?: Viz | null;
  cell: CellFigures;
  introTitle: string;
  intro: string;
  estimateNote: string;
  drawerNote: string;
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

// The claims page (backend/app/claims.py).

export interface RuntimeClaim {
  dellText: string;
  days: number;
  loadUw: number;
  capacitanceF: number;
  usableJ: number;
  usableWh: number;
  noLeakDays: number;
  leakCostDays: number;
  leakShare: number;
  explanation: string;
}

export interface TurboRow {
  id: string;
  label: string;
  dellsFigure: boolean;
  cellA: number | null;
  cellW: number | null;
  addedJ: number;
  daysAtAverage: number;
  daysTyping: number;
  meetsClaim: boolean;
  emptyToCutoffS: number;
  cutoffToFullS: number;
}

export interface TurboClaim {
  dellText: string;
  seconds: number;
  dayJ: number;
  rows: TurboRow[];
  oneDayCellA: number;
  emptyV: number;
  emptyUsableAddedJ: number;
  emptySecondsToCutoff: number;
  explanation: string;
  readingsNote: string;
  exceptionNote: string;
}

export interface MouseRow {
  id: string;
  dellText: string;
  where: string;
  days: number;
  loadAtKeyboardCellUw: number;
  capacitanceLowF: number;
  capacitanceHighF: number;
}

export interface MouseClaim {
  rows: MouseRow[];
  loadLowUw: number;
  loadHighUw: number;
  explanation: string;
  chargingNote: string;
}

export interface ShapeFacts {
  belowCutoffEnergyShare: number;
  belowCutoffTimeShare: number;
  halfEnergyV: number;
  hybridVMax: number;
  hybridVCut: number;
  hybridCapacitanceF: number;
  hybridBelowCutoffEnergyShare: number;
  explanation: string;
  hybridNote: string;
}

export interface ConstantRow {
  id: string;
  label: string;
  value: string;
  estimated: boolean;
  origin: "dell" | "definition" | "estimate";
  reason: string;
}

export interface ClaimsResponse {
  title: string;
  intro: string;
  runtime: RuntimeClaim;
  turbo: TurboClaim;
  mouse: MouseClaim;
  shape: ShapeFacts;
  constants: ConstantRow[];
  sourceLabel: string;
  sourceUrl: string;
  readOn: string;
}
