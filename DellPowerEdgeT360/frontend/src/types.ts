import type { Viz } from "@twinsim/twin-ui";
// Wire types for the T360 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "room"
  | "outlet"
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "power"
  | "management"
  | "network"
  | "expansion";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface TowerRegion {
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

export interface TowerAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: TowerRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type Phase =
  | "unbox"
  | "quiet"
  | "volume"
  | "storage"
  | "card"
  | "cap"
  | "supply"
  | "decide";

export interface TowerState {
  step: number;
  phase: Phase;
  label: string;
  description: string;
  activeRegions: string[];
  buildId: string;
  buildName: string;
  roomsRuledOut: number;
  ruledOutRooms: string[];
  // 1-5 = Dell's acoustical category; 0 while nothing runs.
  acousticCategory: number;
  idleBels: number | null;
  operatingBels: number | null;
  operatingDba: number | null;
  supply: string;
  supplyCount: number;
  wallVolts: number;
  supplyMaxAmps: number;
  socketHeadroomAmps: number;
  socketLimitAmps: number;
  cardWatts: number;
  cardFanFitted: boolean;
  powerCapped: boolean;
  refused: string;
  tables: string[];
  cycleCost: number;
}

export interface CategoryLimit {
  category: number;
  name: string;
  idleMaxBels: number;
  operatingMaxBels: number;
  meaning: string;
}

export interface ModeMarginRow {
  underCeiling: number;
  overQuieter: number | null;
}

export interface BuildRow {
  id: string;
  name: string;
  processor: string;
  memory: string;
  drives: string;
  supply: string;
  cards: string;
  idleBels: number;
  operatingBels: number;
  idleDba: number | null;
  operatingDba: number | null;
  hotMaxBels: number | null;
  category: number;
  roomsRuledOut: number;
  basis: string;
  idleMargin: ModeMarginRow;
  operatingMargin: ModeMarginRow;
  near: boolean;
  // K v (ISO 9296): added to the mean only. null where none was read.
  idleKvBels: number | null;
  operatingKvBels: number | null;
  kvBasis: string;
  upperCategory: number | null;
  marginNote: string;
}

export interface SupplyRow {
  name: string;
  efficiency: string;
  mount: string;
  highLineWatts: number;
  lowLineWatts: number | null;
  maxInputAmps: number | null;
  officeOutlet: boolean;
  reason: string;
}

export interface TowerResponse {
  trace: TowerState[];
  introTitle: string;
  intro: string;
  categories: CategoryLimit[];
  builds: BuildRow[];
  supplies: SupplyRow[];
  conflicts: string[];
  marginCaption: string;
  viz?: Viz | null;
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
