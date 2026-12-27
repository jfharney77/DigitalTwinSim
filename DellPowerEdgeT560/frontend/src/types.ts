import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the T560 office-day visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "room"
  | "outlet"
  | "storage"
  | "raid"
  | "cooling"
  | "cpu"
  | "memory"
  | "power"
  | "management"
  | "network"
  | "expansion"
  | "boot";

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
  // Where power travels on the map (backend twinkit.flow).
  flowPaths?: FlowPathData[];
}

export type DayPhase =
  | "off"
  | "standby"
  | "poweron"
  | "post"
  | "idle"
  | "work"
  | "warm"
  | "cordpull"
  | "settled";

export type SoundMode = "silent" | "idle" | "operating" | "unpublished";

export interface DayState {
  step: number;
  phase: DayPhase;
  label: string;
  description: string;
  activeRegions: string[];
  wallVolts: number;
  // The DC ledger; the three terms sum to dcWatts.
  standbyWatts: number;
  hostWatts: number;
  peripheralWatts: number;
  dcWatts: number;
  // The AC ledger: the supplies' inputs sum to wallWatts, which is also the
  // heat the room receives.
  wallWatts: number;
  supplyAWatts: number;
  supplyBWatts: number;
  roomHeatWatts: number;
  wallAmps: number;
  circuitHeadroomAmps: number;
  suppliesCarrying: number;
  roomTempC: number;
  fanPercent: number;
  // Dell's declared sound power for this state, or null where Dell
  // declares none.
  soundMode: SoundMode;
  soundBels: number | null;
  soundDba: number | null;
  // 1-5 = Dell's acoustical category, 6 = louder than category 5, 0 = no figure.
  acousticCategory: number;
  // What the build needs that an office lacks. Exists to be zero.
  dataHallRequirements: number;
  requirements: string[];
  elapsedMinutes: number;
  cycleCost: number;
}

export interface CategoryLimit {
  category: number;
  name: string;
  idleMaxBels: number;
  operatingMaxBels: number;
  meaning: string;
}

export interface AcousticRow {
  column: string;
  idleBels: number;
  operatingBels: number;
  idleDba: number;
  operatingDba: number;
  warmIdleBels: number;
  hotMaxBels: number;
  category: number;
  office: boolean;
}

export interface SupplyRow {
  name: string;
  efficiency: string;
  cord: string;
  highLineWatts: number;
  lowLineWatts: number | null;
  lowLineAmps: number | null;
  officeOutlet: boolean;
  reason: string;
}

export interface DayResponse {
  trace: DayState[];
  // Leveled landing prose (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // The two published tables the trace is one row of.
  categories: CategoryLimit[];
  acoustics: AcousticRow[];
  supplies: SupplyRow[];
  // Optional drawing declarations (backend/app/viz.py).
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

// --- DCI-120: what a person hears (GET /api/listener) ---

export type RoomId = "hard" | "treated" | "free";

export interface Listener {
  distanceM: number;
  room: RoomId;
  towers: number;
}

export interface RoomOffset {
  distanceM: number;
  offsetDb: number;
}

export interface RoomModel {
  id: RoomId;
  name: string;
  basis: string;
  lengthM: number | null;
  widthM: number | null;
  heightM: number | null;
  surfaceM2: number | null;
  absorption: number | null;
  roomConstantM2: number | null;
  criticalDistanceM: number | null;
  offsets: RoomOffset[];
}

export interface ListenerStep {
  step: number;
  phase: DayPhase;
  soundMode: "silent" | "idle" | "operating" | "unpublished";
  soundBels: number | null;
  dellBystanderDba: number | null;
  soundAtListenerDba: number | null;
  directDba: number | null;
  reverberantDba: number | null;
  tableDba: number[][];
}

export interface BystanderCheck {
  column: string;
  state: string;
  soundBels: number;
  freeFieldDba: number;
  dellDba: number;
  differenceDb: number;
  fits: boolean;
}

export interface ListenerResponse {
  listener: Listener;
  room: RoomModel;
  rooms: RoomModel[];
  steps: ListenerStep[];
  stepBackGainDb: number;
  treatmentGainDb: number;
  secondTowerDb: number;
  check: BystanderCheck[];
  checkToleranceDb: number;
  notes: string[];
  sources: SourceLink[];
}

// TI-119: GET /api/room, the office with the air conditioning off.
export interface HeatBuild {
  id: string;
  name: string;
  basis: string;
  watts: number;
  steadyC: number;
  riseK: number;
  hoursToWarm: number | null;
  hoursToLimit: number | null;
  requiredUa: number | null;
  overLimit: boolean;
  timesQuiet: number;
  tempsC: number[];
}

export interface HeatResponse {
  watts: number;
  ua: number;
  startC: number;
  limitC: number;
  warmC: number;
  airVolumeM3: number;
  airCapacityKjK: number;
  furnitureMultiplier: number;
  capacityKjK: number;
  timeConstantHours: number;
  uaLow: number;
  uaHigh: number;
  hours: number[];
  selected: string;
  builds: HeatBuild[];
  tracedRoomC: number;
  tracedUa: number | null;
  title: string;
  intro: string;
  notes: string[];
  sources: { label: string; url: string }[];
}

// DCI-379: GET /api/evening.
export interface EveningCase {
  id: string;
  name: string;
  basis: string;
  watts: number;
  steadyRiseK: number;
  steadyC: number;
  hoursToCrossing: number | null;
  hoursToWarm: number | null;
  tempAtTraceC: number;
  overLimit: boolean;
  tempsC: number[];
}

export interface EveningBand {
  capacityKjK: number;
  central: boolean;
  timeConstantHours: number;
  idleHoursToCrossing: number | null;
  idleHoursToWarm: number | null;
  workingHoursToCrossing: number | null;
  workingHoursToWarm: number | null;
  heatForTraceW: number;
  buildingShareW: number;
  idleTempsC: number[];
}

export interface EveningResponse {
  ua: number;
  capacityKjK: number;
  startC: number;
  warmC: number;
  limitC: number;
  traceMinutes: number;
  airVolumeM3: number;
  airCapacityKjK: number;
  timeConstantHours: number;
  column: string;
  coldPointC: number;
  coldBels: number;
  warmBels: number;
  categoryLimitBels: number;
  crossingC: number | null;
  crossingFromStartC: number | null;
  heatForTraceW: number;
  buildingShareW: number;
  serverRiseAtTraceK: number;
  hours: number[];
  cases: EveningCase[];
  band: EveningBand[];
  title: string;
  intro: string;
  notes: string[];
  sources: { label: string; url: string }[];
}
