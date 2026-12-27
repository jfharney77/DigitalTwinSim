import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dell Pro 5 Wireless ANC Headset twin. These mirror the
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
  kind: "charge" | "swap" | "supply" | "radio";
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

export type PackPhase =
  | "new"
  | "week"
  | "first-year"
  | "warranty"
  | "faded"
  | "swap"
  | "renewed";

export type Basis = "dell" | "derived" | "assumed";
export type AncMode = "on" | "off";

export interface PackState {
  step: number;
  phase: PackPhase;
  label: string;
  description: string;
  activeRegions: string[];
  flowRegions: string[];
  headsetYears: number;
  packYears: number;
  ratedMah: number;
  capacityMah: number;
  cycleFadeMah: number;
  calendarFadeMah: number;
  capacityPct: number;
  cyclesUsed: number;
  listenAncOffH: number;
  listenAncOnH: number;
  talkAncOffH: number;
  talkAncOnH: number;
  packsFitted: number;
  headsetsReplaced: number;
  charging: boolean;
  inWarranty: boolean;
  elapsedDays: number;
  cycleCost: number;
}

export interface RunTime {
  id: string;
  label: string;
  hours: number | null;
  currentMa: number | null;
  note: string;
}

export interface LineRow {
  id: string;
  model: string;
  name: string;
  status: string;
  capacityMah: number;
  replaceable: boolean;
  replaceableNote: string;
  runTimes: RunTime[];
  fastCharge: string;
  fullChargeMin: number | null;
  price: string;
  source: string;
  sourceUrl: string;
  readOn: string;
  plannable: boolean;
}

export interface Figure {
  id: string;
  label: string;
  value: string;
  basis: Basis;
  note: string;
}

export interface PackResponse {
  trace: PackState[];
  viz?: Viz | null;
  line: LineRow[];
  lineNote: string;
  figures: Figure[];
  figuresNote: string;
  introTitle: string;
  intro: string;
}

export interface SecondEstimateRest {
  id: string;
  label: string;
  restSocPct: number;
  calCoef: number;
}

export interface SecondEstimate {
  rests: SecondEstimateRest[];
  cycCoef: number;
  zCal: number;
  zCyc: number;
  tempC: number;
  horizonYears: number;
  note: string;
}

export interface PlanPreset {
  id: string;
  label: string;
  headset: string;
  callH: number;
  listenH: number;
  anc: AncMode;
}

export interface PlanHeadset {
  id: string;
  label: string;
  capacityMah: number;
  listenAncOffH: number;
  listenAncOnH: number;
  talkAncOffH: number;
  talkAncOnH: number;
  replaceable: boolean;
  endNote: string;
}

export interface PlanResult {
  headset: string;
  callH: number;
  listenH: number;
  anc: AncMode;
  talkMa: number;
  listenMa: number;
  weekMah: number;
  cyclesPerWeek: number;
  cyclesPerYear: number;
  cycleFadePctPerYear: number;
  calendarFadePctPerYear: number;
  fadePctPerYear: number;
  yearsToEnd: number;
  cyclesAtEnd: number;
  calendarShare: number;
  capacityAtWarrantyPct: number;
  outlivesWarranty: boolean;
  packsPer100PerYear: number;
  listenAncOffHAtEnd: number;
}

export interface PlanResponse {
  result: PlanResult;
  headsets: PlanHeadset[];
  presets: PlanPreset[];
  cycleFadePerCycle: number;
  calendarFadePerYear: number;
  weeksPerYear: number;
  endOfLife: number;
  warrantyYears: number;
  second: SecondEstimate;
  title: string;
  intro: string;
  assumption: string;
  secondNote: string;
  sealedNote: string;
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
