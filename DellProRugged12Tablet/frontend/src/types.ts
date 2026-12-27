import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Rugged 12 Tablet visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "environment"
  | "shell"
  | "seal"
  | "display"
  | "cpu"
  | "fan"
  | "battery"
  | "platform";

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

export interface TwinAnatomy {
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
  photo: Photo | null;
}

export type LaptopAnatomy = TwinAnatomy;

export type ShiftPhase = "cab" | "shade" | "sun" | "rain" | "return";
export type Policy = "screen-first" | "clock-first";
export type Limit = "none" | "skin" | "junction" | "battery";

export interface ShiftState {
  step: number;
  phase: ShiftPhase;
  label: string;
  description: string;
  activeRegions: string[];
  policy: Policy;
  ambientC: number;
  sceneLux: number;
  solarIrradianceWm2: number;
  convectionWm2k: number;
  solarW: number;
  cpuW: number;
  backlightW: number;
  platformW: number;
  heatInW: number;
  convectionW: number;
  radiationW: number;
  heatOutW: number;
  shellC: number;
  skinLimitC: number;
  junctionC: number;
  nitsWanted: number;
  nitsGiven: number;
  acr: number;
  readable: boolean;
  cpuWantedW: number;
  cpuGivenUpW: number;
  clockGhz: number;
  limit: Limit;
  batteryWhLeft: number;
  energyWhTotal: number;
  shellTimeConstantS: number;
  elapsedSeconds: number;
  durationSeconds: number;
  cycleCost: number;
}

export interface ShiftResponse {
  trace: ShiftState[];
  viz?: Viz | null;
  scenario: string;
  skinLimitC: number;
  panelMaxNits: number;
  batteryWhInstalled: number;
  introTitle: string;
  intro: string;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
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

export type SunLimit = "none" | "skin" | "junction" | "over-limit";

export interface SunReading {
  angleDeg: number;
  irradianceWm2: number;
  solarW: number;
  cpuW: number;
  backlightW: number;
  platformW: number;
  heatInW: number;
  nitsWanted: number;
  nitsGiven: number;
  acr: number;
  readable: boolean;
  shellC: number;
  limit: SunLimit;
  overLimit: boolean;
}

export interface SunResponse {
  policy: Policy;
  directWm2: number;
  skinLimitC: number;
  releaseAngleDeg: number | null;
  floorsAngleDeg: number | null;
  asHeldAngleDeg: number | null;
  reading: SunReading;
  sweep: SunReading[];
  summary: string;
  zones: { over: string; skin: string; free: string };
  note: string;
}
