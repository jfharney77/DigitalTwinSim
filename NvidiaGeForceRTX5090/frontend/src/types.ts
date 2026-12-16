import type { Viz } from "@twinsim/twin-ui";
// Wire types for the GeForce RTX 5090 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "supply"
  | "board"
  | "cable"
  | "powerpin"
  | "sense"
  | "slot"
  | "merge"
  | "controller"
  | "vrm"
  | "gpu"
  | "memory"
  | "rest"
  | "cooling";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface CardRegion {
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

export interface CardAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: CardRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PowerPhase =
  | "seated"
  | "cabled"
  | "power"
  | "sense"
  | "boot"
  | "idle"
  | "ramp"
  | "full"
  | "sustained"
  | "done"
  | "peak"
  | "trip"
  | "ride";

export interface PowerState {
  step: number;
  // Failure scenario only (half-seated-connector).
  failedRegions?: string[];
  plugFullySeated?: boolean;
  cardPowersOn?: boolean;
  demandWatts?: number;
  ignoredAboveLimitWatts?: number;
  // Supply scenarios only (psu-rides-through, psu-trip).
  systemWatts?: number | null;
  supplyAllowedWatts?: number | null;
  peakDurationMicros?: number;
  connectorSustainedWatts?: number;
  connectorRmsAmps?: number;
  instantWattsAboveLimit?: number;
  supplyTripped?: boolean;
  restartNeeded?: boolean;
  phase: PowerPhase;
  label: string;
  description: string;
  activeRegions: string[];
  sensePinsRead: boolean;
  senseCode: string;
  sensedLimitWatts: number;
  activeLimitWatts: number;
  slotWatts: number;
  connectorWatts: number;
  cardWatts: number;
  gpuWatts: number;
  memoryWatts: number;
  regulatorLossWatts: number;
  restWatts: number;
  headroomWatts: number;
  wattsDrawnAboveSensedLimit: number;
  connectorAmps: number;
  evenSharePinAmps: number;
  pinRatingAmps: number;
  pinMargin: number;
  pinsMonitoredIndividually: number;
  elapsedSeconds: number;
  cycleCost: number;
}

// One state of SENSE0/SENSE1 and what follows (backend/app/engine.py).
export interface SenseRow {
  id: string;
  senseCode: string;
  initialLimitWatts: number;
  sustainedLimitWatts: number;
  cardWatts: number;
  slotWatts: number;
  connectorWatts: number;
  aboveLimitWatts: number;
  ignoredConnectorWatts: number;
  ignoredAboveLimitWatts: number;
  fullPower: boolean;
  powersOn: boolean;
  basis: string;
  fitted: boolean;
}

// The same connector current divided between the six 12 V pins.
export interface SharingRow {
  id: string;
  name: string;
  basis: string;
  connectorWatts: number;
  connectorAmps: number;
  contactMilliohms: number[];
  pinAmps: number[];
  maxPinAmps: number;
  pinRatingAmps: number;
  pinsOverRating: number;
  aboveSensedLimitWatts: number;
  visibleToTheCard: boolean;
}

export interface PsuSupply {
  id: string;
  name: string;
  ratedWatts: number;
  allowedAtPeakWatts: number;
  overCurrentWatts: number;
  basis: string;
}

// One supply rating against the 1 ms peak (backend/app/psu.py).
export interface PsuRow {
  ratedWatts: number;
  averageOverRating: boolean;
  atxAllowedWatts: number;
  atxTrips: boolean;
  olderAllowedWatts: number;
  olderTrips: boolean;
  olderTripsOnLongPeak: boolean;
  fitted: boolean;
}

// One trace the twin can play (GET /api/scenarios).
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  // What is documented and what is this twin's reading.
  basis: string;
  sources: { label: string; url: string }[];
}

export interface PowerResponse {
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
  trace: PowerState[];
  viz?: Viz | null;
  senseTable: SenseRow[];
  sharing: SharingRow[];
  // Present only on a supply scenario's response.
  supply?: PsuSupply;
  psuTable?: PsuRow[];
  psuNote?: string;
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

// The six pins with wire, temperature and wear (backend/app/contact.py,
// GET /api/connector).
export interface PinPath {
  pin: number;
  cardContactMohm: number;
  supplyContactMohm: number;
  wireMohm: number;
  amps: number;
  contactWatts: number;
  wireWattsPerM: number;
  terminalC: number;
  wireC: number;
}

export interface ConnectorState {
  years: number;
  paths: PinPath[];
  maxPinAmps: number;
  pinsOverRating: number;
  runaway: boolean;
}

export interface AgingCase {
  id: "even" | "one-worn" | "reseated-badly" | "uniform-hot";
  eaEv: number;
  ambientC: number;
  startContactsMohm: number[];
  stoppedAtYear: number | null;
  samples: ConnectorState[];
}

export interface SweepResult {
  id: string;
  statement: string;
  holdsAtEstimates: boolean;
  pointsHolding: number;
  points: number;
  compliantHolding: number;
  compliantPoints: number;
  survives: boolean;
}

export interface ConnectorReport {
  title: string;
  intro: string;
  specNote: string;
  loadAmps: number;
  pinRatingAmps: number;
  llcrLimitMohm: number;
  wireMohm: number;
  unevenGoodAmps: number;
  unevenPoorAmps: number;
  peakContactMohm: number;
  peakContactMilliwatts: number;
  evenContactMilliwatts: number;
  runAmps: number;
  contractionBound: number;
  gainWithoutRedistribution: number;
  worsePinKelvinPerMohm: number;
  otherPinKelvinPerMohm: number;
  criticalContactMohm: number;
  ceilingContactMohm: number;
  riseAtRatingK: number;
  riseLimitK: number;
  crowding: { pathsOpen: number; ampsPerWire: number; wireRiseK: number | null }[];
  unevenNeeds: { goodPathMohm: number; badPathMohm: number; badPinAmps: number }[];
  blowup: {
    eaEv: number;
    linearisedYears: number;
    linearisedRatio: number;
    exactYearsToCeiling: number;
  }[];
  cases: AgingCase[];
  results: SweepResult[];
  assumptions: string[];
}
