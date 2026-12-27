import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R7715 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind = "storage" | "cooling" | "cpu" | "dimm" | "riser" | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ServerRegion {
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

export interface ServerAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ServerRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export interface MenuRow {
  id: string;
  model: string;
  cores: number;
  threads: number;
  tdpW: number;
  baseGhz: number;
  cacheMb: number;
  priceDeltaUsd: number;
  listedPriceUsd: number;
  allCoreGhz: number;
  maxGhz: number;
  amdListUsd: number;
  fitsDefaultHeatsink: boolean;
  fSeries: boolean;
  amdUrl: string;
}

export type RateModel = "amd-clocks" | "cube-root";
export type HardwareBasis = "dell-listed" | "flat";

export interface Assumptions {
  model: RateModel;
  hardware: HardwareBasis;
  years: number;
  liquidOverLimit: boolean;
  energyUsdPerKwh: number;
  flatHardwareUsd: number;
  uncoreW: number;
}

export interface CostRequest extends Assumptions {
  licencePerCoreYear: number;
}

export interface PartCost {
  id: string;
  model: string;
  cores: number;
  tdpW: number;
  rate: number;
  work: number;
  hardwareUsd: number;
  hardwareYearUsd: number;
  licenceYearUsd: number;
  energyYearUsd: number;
  costYearUsd: number;
  costPerWork: number;
  fitsDefaultHeatsink: boolean;
  best: boolean;
}

export interface PartLine {
  id: string;
  model: string;
  cores: number;
  intercept: number;
  slope: number;
  onEnvelope: boolean;
}

export interface Crossover {
  licencePerCoreYear: number;
  fromId: string;
  toId: string;
}

export interface Basis {
  estimate: boolean;
  workUnit: string;
  rate: string;
  hardware: string;
  estimates: string[];
}

export type LicencePhase = string;

export interface LicenceState {
  step: number;
  phase: LicencePhase;
  label: string;
  description: string;
  activeRegions: string[];
  licencePerCoreYear: number;
  best: string;
  bestModel: string;
  bestCores: number;
  bestTdpW: number;
  bestCostPerWork: number;
  wattsPerCore: number;
  fitsDefaultHeatsink: boolean;
  hardwareYearUsd: number;
  licenceYearUsd: number;
  energyYearUsd: number;
  costYearUsd: number;
  licenceSharePct: number;
  runnerUp: string;
  runnerUpCostPerWork: number;
  mostCoresCostPerWork: number;
  fewestFastCoresCostPerWork: number;
  table: PartCost[];
  estimate: boolean;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  basis: string;
  sources: SourceLink[];
}

export interface ContrastLink {
  twin: string;
  title: string;
  frontendPort: number;
  note: string;
}

export interface LicenceResponse {
  scenario: ScenarioInfo;
  trace: LicenceState[];
  menu: MenuRow[];
  assumptions: Assumptions;
  basis: Basis;
  lines: PartLine[];
  crossovers: Crossover[];
  contrast: ContrastLink[];
  viz?: Viz | null;
  introTitle: string;
  intro: string;
}

export interface CostAnswer {
  assumptions: Assumptions;
  basis: Basis;
  licencePerCoreYear: number;
  best: string;
  bestModel: string;
  fitsDefaultHeatsink: boolean;
  licenceSharePct: number;
  table: PartCost[];
  lines: PartLine[];
  crossovers: Crossover[];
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
  licencePerCoreYear: number | null;
}
