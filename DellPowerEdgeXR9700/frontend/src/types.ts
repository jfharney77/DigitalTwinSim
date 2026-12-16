import type { FlowPathData } from "@twinsim/twin-ui";
import type { Viz } from "@twinsim/twin-ui";
// Wire types for the XR9700 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "enclosure"
  | "soc"
  | "memory"
  | "network"
  | "storage"
  | "power"
  | "management"
  | "heater"
  | "coldplate"
  | "pump"
  | "exchanger"
  | "ambient"
  | "seal"
  | "mount";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface BoxRegion {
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

export interface BoxAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: BoxRegion[];
  // Where coolant, power or data travels, and the trace field that says how much.
  flowPaths?: FlowPathData[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PowerOnPhase =
  | "off"
  | "standby"
  | "preheat"
  | "boot"
  | "onair"
  | "load"
  | "hotday"
  | "evening";

export interface PowerOnState {
  step: number;
  phase: PowerOnPhase;
  label: string;
  description: string;
  activeRegions: string[];
  ambientC: number;
  sunOnShell: boolean;
  insideWatts: number;
  shellWatts: number;
  warmingWatts: number;
  ventedWatts: number;
  // Exists to be zero: the enclosure has no opening for outside air.
  outsideAirThroughEnclosureCfm: number;
  heaterWatts: number;
  pumpPercent: number;
  // Outside air plus the sun's rise; the lump's temperature with the pump off.
  sinkC: number;
  coolantC: number;
  siliconC: number;
  limitC: number;
  headroomC: number;
  sectorsOnAir: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Seconds to the limit if the pump stopped now, [plate only, whole warmed
  // mass]; absent while the pump is off.
  pumpStopSeconds?: [number, number];
  // The shell balance behind a sunlit step; absent everywhere else.
  sunWatts?: number;
  skyC?: number;
  shellC?: number;
  windMs?: number;
  paint?: string;
  orientation?: string;
}

export type Paint = "white" | "gray" | "dark";
export type Orientation = "ew" | "ns";
export type Wind = "calm" | "breeze" | "windy";

export interface WeatherChoice {
  paint: Paint;
  orientation: Orientation;
  wind: Wind;
}

export interface WeatherHour {
  solarHour: number;
  airC: number;
  sunW: number;
  siliconC: number;
}

export interface WeatherWind {
  wind: Wind;
  windMs: number;
  siliconC: number;
  shadeSiliconC: number;
  sunCostK: number;
  hottestDayC: number;
}

export interface WeatherResponse extends WeatherChoice {
  absorptance: number;
  windMs: number;
  state: PowerOnState;
  peakSolarHour: number;
  ratedMaxC: number;
  limitC: number;
  hottestDayC: number;
  calmCostK: number;
  winds: WeatherWind[];
  day: WeatherHour[];
}

export interface ColdStartChoice {
  leak: number; // W/K from the warmed mass to the shell
  ambient: number; // °C
  heater: number; // W
}

export interface ColdStartPoint {
  seconds: number;
  temperatureC: number;
  leakWatts: number;
  storedJoules: number;
  leakedJoules: number;
  suppliedJoules: number;
}

export interface ColdStartResponse {
  leakWPerK: number;
  ambientC: number;
  heaterWatts: number;
  powerWatts: number;
  thresholdC: number;
  heatCapacityJPerK: number;
  verdict: "lossless" | "reaches" | "never";
  preheatSeconds: number | null;
  losslessSeconds: number;
  limitLeakWPerK: number | null;
  settleC: number | null;
  curve: ColdStartPoint[];
  verdictText: string;
  note: string;
}

export type PumpStopPhase = "load" | "hotday" | "evening";

export interface PumpStopMoment {
  seconds: number;
  coolantC: number;
  siliconC: number;
  processorWatts: number;
  sectorsOnAir: number;
  throttling: boolean;
  switchedOff: boolean;
}

export interface PumpStopRun {
  shed: boolean;
  coolantJPerK: number;
  limitSeconds: number | null;
  offSeconds: number | null;
  points: PumpStopMoment[];
}

export interface PumpStopResponse {
  phase: PumpStopPhase;
  ambientC: number;
  headroomC: number;
  limitC: number;
  loadWatts: number;
  shedAtSeconds: number;
  shedToWatts: number;
  throttleOnlySeconds: [number, number];
  shedAtOnceSeconds: [number, number];
  runs: PumpStopRun[];
  note: string;
  verdict: string;
}

export interface PowerOnResponse {
  trace: PowerOnState[];
  viz?: Viz | null;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  weatherNote: string;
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
