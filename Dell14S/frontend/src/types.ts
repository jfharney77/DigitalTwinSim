// Mirrors backend/app/models.py (camelCase over the wire), by hand.
import type { Viz } from "@twinsim/twin-ui";

export type RegionKind =
  | "soc" | "memory" | "storage" | "wireless" | "io" | "power" | "battery"
  | "display" | "cooling" | "audio";

export type DayPhase = "boot" | "productivity" | "call" | "streaming" | "video" | "sleep";

export type Basis = "dell-claim" | "borrowed" | "estimate";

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

export interface DayState {
  step: number;
  phase: DayPhase;
  label: string;
  description: string;
  activeRegions: string[];
  platformWatts: number;
  panelWatts: number;
  systemWatts: number;
  drawnWh: number;
  batteryWhRemaining: number;
  hoursLeft: number;
  basis: Basis;
  claimHours: number | null;
  claimWatts: number | null;
  claimProcessor: string | null;
  elapsedSeconds: number;
  durationSeconds: number;
  cycleCost: number;
}

export interface DayResponse {
  trace: DayState[];
  viz?: Viz | null;
  config: string;
  batteryWh: number;
  introTitle: string;
  intro: string;
}

export interface ComparedClaim {
  machine: string;
  name: string;
  workload: "productivity" | "streaming" | "video";
  hours: number;
  claimWatts: number;
  processor: string;
  memory: string;
  storage: string;
  test: string;
  conditions: string;
  panelEstimateWatts: number;
  platformRemainderWatts: number;
  sharedModelWatts: number | null;
  residualPercent: number | null;
  source: SourceLink;
}

export interface CompareResponse {
  batteryWh: number;
  claims: ComparedClaim[];
  ratios: {
    machine: string;
    name: string;
    streamingHours: number;
    productivityHours: number;
    ratio: number;
  }[];
  ratioOfRatios: number;
  streamingFactor: number;
  productivityFactor: number;
  findings: { id: string; title: string; text: string }[];
  estimateNote: string;
  conflicts: string[];
  notPublished: string[];
}

export type MixWorkload = "productivity" | "streaming" | "video";

export interface MixRow {
  workload: MixWorkload;
  hours: number;
  watts: number;
  basis: "dell-claim" | "borrowed" | "estimate";
  processor: string;
  testedOn: string;
}

export interface MixScreen {
  id: string;
  label: string;
  panel: string | null;
  nits: number;
  rows: MixRow[];
  equalThirdsWatts: number;
  equalThirdsHours: number;
  meanOfHours: number;
}

export interface MixResponse {
  batteryWh: number;
  lead: string;
  meanNote: string;
  needNote: string;
  dellNote: string;
  screenNote: string;
  testNote: string;
  defaultNeedHours: number;
  machines: { machine: string; name: string; screens: MixScreen[] }[];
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
