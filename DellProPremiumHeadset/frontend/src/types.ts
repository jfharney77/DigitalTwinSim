import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dell Pro Premium Wireless ANC Headset twin. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "charger"
  | "battery"
  | "soc"
  | "driver"
  | "mode"
  | "model"
  | "usb"
  | "host";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface HeadsetRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  zone: string; // "outside" | "bay" | "headset"
  photo: Photo | null;
}

export interface MapLink {
  a: string;
  b: string;
  kind: "charge" | "supply" | "radio";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface HeadsetAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: HeadsetRegion[];
  links: MapLink[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type DayPhase =
  | "undocked"
  | "morning-music"
  | "first-call"
  | "focus"
  | "lunch"
  | "afternoon-call"
  | "between-calls"
  | "second-call"
  | "wrap-up"
  | "dock"
  | "evening";

export type Basis = "dell" | "derived" | "assumed";
export type Activity = "start" | "listen" | "talk" | "off" | "dock";

export interface DayState {
  step: number;
  phase: DayPhase;
  label: string;
  description: string;
  activeRegions: string[];
  flowRegions: string[];
  clock: string;
  elapsedMin: number;
  durationMin: number;
  activity: Activity;
  anc: boolean;
  currentMa: number;
  stepMah: number;
  ratedMah: number;
  dockedMah: number;
  suppliedMah: number;
  chargeMah: number;
  chargePct: number;
  listenMah: number;
  talkMah: number;
  usedMah: number;
  ledgerGapMah: number;
  listenH: number;
  talkH: number;
  listenLeftH: number;
  talkLeftH: number;
  charging: boolean;
  cycleCost: number;
}

export interface ModeRow {
  id: string;
  label: string;
  hours: number;
  currentMa: number;
  currentLowMa: number;
  currentHighMa: number;
  dellText: string;
}

export interface CostRow {
  id: string;
  label: string;
  ma: number;
  lowMa: number | null;
  highMa: number | null;
  sum: string;
  note: string;
}

export interface QuickChargeRow {
  id: string;
  label: string;
  anc: boolean;
  mah: number;
  chargeMa: number;
  shareOfPackPct: number;
  volts: number;
  cellW: number;
  efficiencyPct: number;
  dells: boolean;
  note: string;
}

export interface DayRow {
  callsH: number;
  listenH: number;
  hours: number;
  anc: boolean;
  talkMa: number;
  listenMa: number;
  callsMah: number;
  listenMah: number;
  mah: number;
  shareOfPackPct: number;
  daysPerCharge: number | null;
  quickChargeShareOfDayPct: number | null;
}

export interface LineRow {
  id: string;
  model: string;
  name: string;
  twin: string;
  capacityMah: number;
  modes: ModeRow[];
  fastCharge: string;
  microphones: string;
  price: string;
  source: string;
  sourceUrl: string;
  readOn: string;
}

export interface Figure {
  id: string;
  label: string;
  value: string;
  basis: Basis;
  note: string;
}

export interface Estimate {
  id: string;
  value: number;
  unit: string;
  why: string;
}

export interface Ledger {
  capacityMah: number;
  modes: ModeRow[];
  costs: CostRow[];
  costsNote: string;
  quickCharge: QuickChargeRow[];
  quickChargeNote: string;
  days: DayRow[];
  daysNote: string;
  line: LineRow[];
  lineNote: string;
  estimates: Estimate[];
}

export interface PlanResponse {
  result: DayRow;
  capacityMah: number;
  listenAncOffH: number;
  listenAncOnH: number;
  talkAncOffH: number;
  talkAncOnH: number;
  quickChargeMah: number;
  maxHours: number;
  title: string;
  intro: string;
  assumption: string;
}

export interface DayResponse {
  trace: DayState[];
  viz?: Viz | null;
  ledger: Ledger;
  figures: Figure[];
  figuresNote: string;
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
