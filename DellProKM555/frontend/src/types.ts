import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dell Pro 5 Silent Compact Keyboard and Mouse (KM555)
// twin. These mirror the pydantic models in backend/app/models.py, which
// serialize snake_case → camelCase.

export type RegionKind =
  | "battery"
  | "dcdc"
  | "input"
  | "sensor"
  | "controller"
  | "radio"
  | "peripheral"
  | "client";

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
  // Which part of the picture the region is in: "keyboard", "mouse" or
  // "desk". The renderer outlines the two devices from this field.
  zone: string;
  photo: Photo | null;
}

// One drawn connection between two regions, by region id, from a to b.
export interface MapLink {
  a: string;
  b: string;
  kind: "power" | "radio" | "usb";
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

export type DeskPhase =
  | "unbox"
  | "pair"
  | "workday"
  | "evening"
  | "weekend"
  | "months"
  | "mouse-low"
  | "keyboard-low";

export type DeviceMode = "off" | "awake" | "asleep" | "spent";

export interface DeskState {
  step: number;
  phase: DeskPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // The regions charge is moving through at this step.
  flowRegions: string[];
  kbMode: DeviceMode;
  mouseMode: DeviceMode;
  // Days and months since the cells went in.
  day: number;
  month: number;
  // The keyboard's ledger, mAh at its cells:
  // kbCapacityMah = kbAwakeMah + kbAsleepMah + kbKeystrokeMah + kbRemainingMah.
  kbCapacityMah: number;
  kbAwakeMah: number;
  kbAsleepMah: number;
  kbKeystrokeMah: number;
  kbRemainingMah: number;
  kbRemainingPct: number;
  kbKeystrokeShare: number;
  kbAverageUa: number;
  kbMonthsLeft: number;
  // The mouse's ledger, mAh at its cell:
  // mouseCapacityMah = mouseMovingMah + mouseIdleMah + mouseAsleepMah
  //                    + mouseBoostLossMah + mouseRemainingMah.
  mouseCapacityMah: number;
  mouseMovingMah: number;
  mouseIdleMah: number;
  mouseAsleepMah: number;
  mouseBoostLossMah: number;
  mouseRemainingMah: number;
  mouseRemainingPct: number;
  mouseAverageUa: number;
  mouseMonthsLeft: number;
  mouseCellNumber: number;
  // The hero counter: it exists to be 0.
  unaccountedMah: number;
  elapsedMs: number;
  cycleCost: number;
}

// The model the trace runs on. Dell's figures are the 36 months and the cell
// counts; every other figure is the twin's estimate.
export interface DeskFigures {
  claimMonths: number;
  daysPerMonth: number;
  kbCells: number;
  mouseCells: number;
  kbCapacityMah: number;
  mouseCapacityMah: number;
  kbPackV: number;
  mouseCellV: number;
  kbAwakeUa: number;
  sleepUa: number;
  qKeyUc: number;
  mouseMoveUa: number;
  mouseIdleUa: number;
  railV: number;
  boostEta: number;
  awakeH: number;
  keystrokes: number;
  moveH: number;
  activeDays: number;
  kbMonths: number;
  mouseMonths: number;
  kbImpliedUa: number;
  mouseImpliedUa: number;
  keystrokeShareOfBattery: number;
  keystrokesPerAwakeHour: number;
}

export interface WeekResponse {
  trace: DeskState[];
  viz?: Viz | null;
  figures: DeskFigures;
  introTitle: string;
  intro: string;
  estimateNote: string;
  averageNote: string;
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

// The claims page: Dell's one sentence and what it implies for each device.

export interface ImpliedRow {
  id: string;
  device: string;
  cells: string;
  capacityMah: number;
  impliedUa: number;
  defaultUa: number;
  defaultMonths: number;
}

export interface KeyboardRow {
  id: string;
  label: string;
  awakeH: number;
  activeDays: number;
  typingDays: number;
  keystrokes: number;
  awakeUa: number;
  months: number;
  change: number;
  meetsClaim: boolean;
}

export interface MouseRow {
  id: string;
  label: string;
  moveH: number;
  months: number;
  cellsPerYear: number;
  meetsClaim: boolean;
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
  dellText: string;
  dellFootnote: string;
  implied: ImpliedRow[];
  impliedNote: string;
  keyboard: KeyboardRow[];
  keyboardNote: string;
  kbAwakeHForClaim: number;
  keystrokeShare: number;
  keystrokesPerAwakeHour: number;
  mouse: MouseRow[];
  mouseNote: string;
  mouseMoveHForClaim: number;
  notModelled: string;
  constants: ConstantRow[];
  sourceLabel: string;
  sourceUrl: string;
  readOn: string;
}
