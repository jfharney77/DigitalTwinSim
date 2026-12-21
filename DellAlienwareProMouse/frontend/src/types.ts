// Mirror of backend/app/models.py (camelCase over the wire).
// Checked by tools/check_wire_keys.py.

import type { Viz } from "@twinsim/twin-ui";

export type RegionKind =
  | "input"
  | "sensor"
  | "soc"
  | "radio"
  | "battery"
  | "dcin"
  | "timing"
  | "wireless"
  | "cable"
  | "host";

export type ClickPhase =
  | "idle"
  | "press"
  | "switch"
  | "sample"
  | "report"
  | "dongle"
  | "cable"
  | "host";

export type LinkMode = "wireless" | "wired";
export type RuntimeSource = "dell" | "estimate";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface MouseRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  zone: string;
  photo: Photo | null;
}

export interface MapLink {
  a: string;
  b: string;
  kind: "signal" | "radio" | "usb" | "power" | "charge";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface MouseAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: MouseRegion[];
  links: MapLink[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export interface ClickState {
  step: number;
  phase: ClickPhase;
  label: string;
  description: string;
  activeRegions: string[];
  flowRegions: string[];
  link: LinkMode;
  rateHz: number;
  rateOnDellsPage: boolean;
  wirelessOffered: boolean;
  intervalMs: number;
  waitMs: number;
  worstWaitMs: number;
  dellResponseMs: number | null;
  waitSavedMs: number;
  drainRelative: number;
  fixedDrain: number;
  reportDrain: number;
  drainUnplaced: number;
  runtimeH: number;
  runtimeSource: RuntimeSource;
  hoursGivenUp: number;
  msBoughtPerHourOfBattery: number;
  dpi: number;
  speedIps: number;
  countsPerReport: number;
  reportFieldMax: number;
  clips: boolean;
  clickAgeMs: number;
  cycleCost: number;
}

export interface RateRow {
  rateHz: number;
  scenario: string | null;
  link: LinkMode;
  onDellsPage: boolean;
  wirelessOffered: boolean;
  intervalMs: number;
  waitMs: number;
  dellResponseMs: number | null;
  drainRelative: number;
  runtimeH: number;
  runtimeSource: RuntimeSource;
  waitSavedMs: number;
  hoursGivenUp: number;
  msBoughtPerHourOfBattery: number;
  countsPerReportAtMax: number;
  clipsAtMax: boolean;
}

export interface MotionCell {
  dpi: number;
  speedIps: number;
  countsPerSecond: number;
  minRateHz: number;
  countsPerReport: number[];
  clips: boolean[];
}

export interface MouseFigures {
  runtimeRatio: number;
  fixedShare: number;
  reportShare: number;
  fixedAsRateHz: number;
  reportBits: number;
  reportFieldMax: number;
  maxDpi: number;
  maxSpeedIps: number;
  minRateNoClipHz: number;
  reflexSavedMs: number;
}

export interface ClickResponse {
  scenario: string | null;
  trace: ClickState[];
  viz: Viz | null;
  figures: MouseFigures;
  rates: RateRow[];
  motion: MotionCell[];
  introTitle: string;
  intro: string;
  estimateNote: string;
  widthNote: string;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  rateHz: number;
  link: LinkMode;
  onDellsPage: boolean;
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

export interface DellFactRow {
  id: string;
  label: string;
  text: string;
}

export interface CapacityRow {
  id: string;
  label: string;
  eta: number;
  estimated: boolean;
  chargeWh: number;
  draw1khzMw: number;
  capacityWh: number;
  capacityMah: number;
  fixedMw: number;
  perReportUj: number;
}

export interface ConstantRow {
  id: string;
  label: string;
  value: string;
  estimated: boolean;
  origin: "dell" | "definition" | "estimate" | "twin";
  reason: string;
}

export interface ClaimsResponse {
  title: string;
  intro: string;
  facts: DellFactRow[];
  rates: RateRow[];
  figures: MouseFigures;
  lineNote: string;
  responseNote: string;
  wiredNote: string;
  capacity: CapacityRow[];
  capacityNote: string;
  motion: MotionCell[];
  widthNote: string;
  reflexShare: number;
  reflexNote: string;
  notStated: string[];
  constants: ConstantRow[];
  sourceLabel: string;
  sourceUrl: string;
  readOn: string;
}
