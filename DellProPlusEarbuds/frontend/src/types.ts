import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dell Pro Plus Earbuds twin. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "host"
  | "usb"
  | "radio"
  | "soc"
  | "driver"
  | "mode"
  | "model"
  | "charger"
  | "management";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface EarbudRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which part of the picture the region is in: "hosts", "air", "earbuds" or
  // "case". The renderer outlines the earbuds from this field.
  zone: string;
  photo: Photo | null;
}

// One drawn connection between two regions, by region id.
export interface MapLink {
  a: string;
  b: string;
  kind: "usb" | "receiver" | "bluetooth" | "downlink" | "uplink";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface EarbudAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: EarbudRegion[];
  links: MapLink[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type DayPhase =
  | "case-closed"
  | "paired"
  | "connected"
  | "media"
  | "switch"
  | "call"
  | "resume"
  | "docked";

export type RadioPath = "receiver" | "bluetooth";
export type HostStatus = "paired" | "connected" | "playing" | "paused" | "ringing" | "in-call";
export type Stream = "none" | "media" | "call";
export type ListeningMode = "anc" | "transparency";

export interface HostLink {
  id: string;
  label: string;
  path: RadioPath;
  status: HostStatus;
  paired: boolean;
  connected: boolean;
  heard: boolean;
}

export interface EarbudState {
  step: number;
  phase: DayPhase;
  label: string;
  description: string;
  activeRegions: string[];
  // The regions on the path of the one host that is heard.
  heardRegions: string[];
  hosts: HostLink[];
  hostsPaired: number;
  hostsConnected: number;
  hostsHeard: number;
  hostsWaiting: number;
  hostsNotLinked: number;
  hostsWanting: number;
  hostsHeardBeyondOne: number;
  activeHost: string | null;
  activePath: RadioPath | null;
  stream: Stream;
  pausedHost: string | null;
  // null when the earbuds are not in the ears.
  listeningMode: ListeningMode | null;
  micOpen: boolean;
  caseOpen: boolean;
  earbudsInCase: boolean;
  receiverInCase: boolean;
  elapsedMs: number;
  cycleCost: number;
}

export interface ArbitrationRow {
  id: string;
  incumbent: string;
  challenger: string;
  winner: "incumbent" | "challenger";
  outcome: string;
  loser: string;
  basis: string;
}

export interface DayResponse {
  trace: EarbudState[];
  viz?: Viz | null;
  pairingLimit: number;
  arbitration: ArbitrationRow[];
  arbitrationNote: string;
  // Leveled landing prose for the day page (backend/app/anatomy.py).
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

export interface BatteryPreset {
  id: string;
  label: string;
  mediaH: number;
  callH: number;
  chargeUsed: number;
}

// GET /api/battery: only the fields the panel reads.
export interface BatteryResponse {
  mediaH: number;
  callH: number;
  mediaRatedH: number;
  callRatedH: number;
  musicHoursPerCallHour: number;
  quickChargeMinutes: number;
  quickChargeMediaH: number;
  presets: BatteryPreset[];
  title: string;
  intro: string;
  assumption: string;
  ancNote: string;
  caseNote: string;
  fitsText: string;
  doesNotFitText: string;
}

export interface RadioFigure {
  id: string;
  label: string;
  value: number;
  unit: string;
  source: string;
  basis: string;
  url: string | null;
}

export interface RadioMotion {
  id: string;
  label: string;
  speed: number;
  dopplerHz: number;
  coherenceMs: number;
  source: string;
}

export interface RadioBuffer {
  ms: number;
  label: string;
  basis: string;
  source: string;
  url: string | null;
}

export interface RadioCase {
  motion: string;
  bufferMs: number;
  looks: number;
  perMin: number[];
  counted: number;
  neededDb: number;
  atFloor: boolean;
  rangeM: number;
}

export interface RadioNow {
  motion: string;
  bufferMs: number;
  distanceM: number;
  bodyDb: number;
  looks: number;
  marginDb: number;
  shareFaded: number;
  fadesPerMin: number;
  meanFadeMs: number;
  dropoutsPerMin: number | null;
  counted: boolean;
  approxPerMin: number;
  neededDb: number;
  rangeM: number;
}

// GET /api/radio
export interface RadioResponse {
  title: string;
  intro: string;
  how: string[];
  now: RadioNow;
  marginAtOneMetreDb: number;
  frequencyHz: number;
  targetPerMin: number;
  budget: RadioFigure[];
  motions: RadioMotion[];
  buffers: RadioBuffer[];
  looks: number[];
  marginsDb: number[];
  cases: RadioCase[];
  stripStepsPerCycle: number;
  stripOneLook: number[];
  stripBestOfFour: number[];
  stripNote: string;
  hoppingNote: string;
  multipointNote: string;
  clearViewNote: string;
  estimateNote: string;
}
