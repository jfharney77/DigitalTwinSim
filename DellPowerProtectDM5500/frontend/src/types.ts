import type { Viz } from "@twinsim/twin-ui";
// Wire types for the DM5500 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "control"
  | "license"
  | "cloud"
  | "boot"
  | "cache"
  | "hostdrive"
  | "drive"
  | "array";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ApplianceRegion {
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

export interface OpenQuestion {
  title: string;
  detail: string;
}

export interface ApplianceAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ApplianceRegion[];
  stats: Stat[];
  openQuestions: OpenQuestion[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type CapacityPhase =
  | "racked"
  | "stack"
  | "licensed"
  | "fill"
  | "cache"
  | "drives"
  | "ladder"
  | "enclosure-1"
  | "enclosure-2"
  | "enclosure-3"
  | "steady";

// What is in one of the server's 24 slots.
export type SlotFill = "filler" | "boot" | "cache" | "internal" | "customer";

export interface CapacityState {
  step: number;
  phase: CapacityPhase;
  label: string;
  description: string;
  activeRegions: string[];
  softwareUp: boolean;
  slots: SlotFill[];
  customerDrives: number;
  slotThreeFilled: boolean;
  enclosures: number;
  idleDrives: number;
  rawTb: number;
  allowedTb: number;
  licensedTb: number;
  storedTb: number;
  cloudTierTb: number;
  cacheTb: number;
  cacheGbPerTb: number;
  stepsBought: number[];
  lastStepTb: number;
  licensedAboveFittedTb: number;
  capacityAboveCacheTb: number;
  elapsedDays: number;
  cycleCost: number;
}

// One licence Dell sells and the least hardware that allows it.
export interface Rung {
  tb: number;
  stepTb: number;
  customerDrives: number;
  slotThree: boolean;
  enclosures: number;
  rawTb: number;
  cacheGbPerTb: number;
}

export interface BuildRow {
  id: string;
  name: string;
  drives: string;
  rawTb: number;
  allowedTb: number;
  addedTb: number;
  usableOverRaw: number;
  cacheTb: number;
  cacheGbPerTb: number;
  source: string;
}

export interface Arithmetic {
  ladder: Rung[];
  builds: BuildRow[];
  cacheRuleTb: number;
  licenceStepTb: number;
  maxLicenceTb: number;
  defaultLicenceTb: number;
  defaultLicenceDays: number;
  cloudPerActive: number;
  uiInstalledTwoEnclosuresTb: number;
  note: string;
}

// GET /api/scenarios: the other order of work.
export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  idleDrives: number;
  rawTb: number;
  allowedTb: number;
}

export interface CapacityResponse {
  trace: CapacityState[];
  viz?: Viz | null;
  arithmetic: Arithmetic;
  // null on the default trace.
  scenario: string | null;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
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
