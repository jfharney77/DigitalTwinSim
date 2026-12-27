import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Z9964F-ON visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "ghost"
  | "spine"
  | "manager"
  | "optics"
  | "leaf"
  | "endpoint"
  | "chassis"
  | "asic"
  | "ports"
  | "nos";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface FabricRegion {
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

export interface FabricAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: FabricRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type FabricPhase =
  | "off"
  | "power"
  | "nos"
  | "breakout"
  | "linktrain"
  | "fabric"
  | "scale"
  | "steady";

export interface FabricState {
  step: number;
  phase: FabricPhase;
  label: string;
  description: string;
  activeRegions: string[];
  breakoutPorts: number;
  tiers: number;
  endpointsReachable: number;
  maxHops: number;
  switchesUsed: number;
  opticsUsed: number;
  fabricMaxKw: number;
  cfTiers: number;
  cfMaxHops: number;
  cfSwitches: number;
  cfOptics: number;
  cfFabricMaxKw: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface Arithmetic {
  radix: number;
  cfRadix: number;
  linkGbps: number;
  twoTierCeiling: number;
  cfTwoTierCeiling: number;
  switchMaxWatts: number;
  cfSwitchMaxWatts: number;
}

export interface FabricResponse {
  trace: FabricState[];
  viz?: Viz | null;
  arithmetic: Arithmetic;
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

// GET /api/counterfactual: the other machine as a map, for the side-by-side
// view. Same regions in the same places, roles swapped.
export interface Counterfactual {
  baseTitle: string;
  title: string;
  note: string;
  captions: string[];
  anatomy: FabricAnatomy;
  litWith: Record<string, string[]>;
}

// DCI-158: the optics thermal model. Every input carries its source; only
// Dell's figures are not estimates.
export interface ThermalInput {
  id: string;
  label: string;
  unit: string;
  value: number;
  estimated: boolean;
  source: string;
}

export interface ThermalRow {
  tIn: number;
  intakeSpeed: number | null;
  intakeFanW: number | null;
  intakeCaseC: number | null;
  exhaustSpeed: number | null;
  exhaustFanW: number | null;
  exhaustCaseC: number | null;
  exhaustPreheatK: number | null;
}

export interface ThermalResponse {
  inputs: ThermalInput[];
  rows: ThermalRow[];
  intakeCeilingC: number;
  exhaustCeilingC: number;
  exhaustMinimiser: number;
  typicalInletC: number;
  flGapW: number;
  fleetSwitches: number;
  fleetEndpoints: number;
  fleetOrientationMwhYear: number;
  note: string;
}

// TI-063: GET /api/reliability.
export interface ReliabilityDesign {
  id: string;
  label: string;
  radix: number;
  tiers: number;
  switches: number;
  linkEnds: number;
  endpointsPerLeaf: number;
  leaves: number;
  accessLinkEnds: number;
  topSwitches: number;
  hoursPerSwitchFailure: number;
  hoursPerLinkEndFailure: number;
  interruptsPerWeek: number;
  cuttingInterruptsPerWeek: number;
  strandedEndpointHoursPerYear: number;
}

export interface ReliabilityResponse {
  endpoints: number;
  switchMtbfHours: number;
  linkEndMtbfHours: number;
  repairHours: number;
  switchMtbfChoices: number[];
  linkEndMtbfChoices: number[];
  designs: ReliabilityDesign[];
  highlightRegions: string[];
  finding: string;
  assumptions: string[];
}
