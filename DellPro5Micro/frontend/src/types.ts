import type { FlowPathData } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Pro 5 Micro visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "mains"
  | "adapter"
  | "peripheral"
  | "dcin"
  | "usb"
  | "video"
  | "network"
  | "module"
  | "regulator"
  | "management"
  | "soc"
  | "cooling"
  | "memory"
  | "storage"
  | "wireless";

export type Zone = "outside" | "chassis";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface DeskRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Inside the chassis or outside it; the renderer outlines each zone
  // from this field.
  zone: Zone;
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

export interface DeskAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: DeskRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  flowPaths?: FlowPathData[];
}

export type DayPhase =
  | "off"
  | "plug"
  | "boot"
  | "idle"
  | "burst"
  | "sustained"
  | "loaded"
  | "standby";

export interface PowerState {
  step: number;
  phase: DayPhase;
  label: string;
  description: string;
  activeRegions: string[];
  adapterConnected: boolean;
  adapterRatingWatts: number;
  // The ledger's five columns.
  packageWatts: number;
  memoryWatts: number;
  storageWatts: number;
  platformWatts: number;
  portsWatts: number;
  systemWatts: number;
  headroomWatts: number;
  // The hero counters: zero on every step.
  overBudgetWatts: number;
  internalPowerSupplies: number;
  wallWatts: number;
  adapterLossWatts: number;
  chassisHeatWatts: number;
  fanPercent: number;
  performancePercent: number;
  cycleCost: number;
}

export interface WorkdayResponse {
  trace: PowerState[];
  viz?: Viz | null;
  adapterRatingWatts: number;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
}

export interface SourceStep {
  step: number;
  phase: DayPhase;
  label: string;
  systemWatts: number;
  headroomWatts: number;
  overWatts: number;
  portsAllowedWatts: number;
}

export interface SourceColumn {
  sourceWatts: number;
  acceptance: "dell-names-it" | "unpublished";
  acceptanceNote: string;
  steps: SourceStep[];
}

export interface MonitorExample {
  name: string;
  sourceWatts: number;
  basis: string;
  directory: string;
  devPort: number;
}

export interface SourcesResponse {
  title: string;
  intro: string;
  caveat: string;
  sources: SourceColumn[];
  examples: MonitorExample[];
}

export interface SupplyStep {
  step: number;
  phase: DayPhase;
  headroomWatts: number;
  overWatts: number;
  headroomLowWatts: number;
  overLowWatts: number;
  sourceWatts: number | null;
  cableLossWatts: number | null;
  wallWatts: number | null;
  adapterLossWatts: number | null;
}

export interface Supply {
  id: string;
  name: string;
  sourceRatingWatts: number;
  cableAmps: number | null;
  contractAmps: number | null;
  cableOhms: number | null;
  boardMaxWatts: number;
  boardMaxLowWatts: number;
  steps: SupplyStep[];
}

export interface SuppliesResponse {
  title: string;
  intro: string;
  caveat: string;
  nominalVolts: number;
  lowVolts: number;
  figures: { label: string; value: string; basis: string }[];
  supplies: Supply[];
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
