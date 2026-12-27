import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dell Pro 5 Wireless Speakerphone twin. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "charger"
  | "battery"
  | "soc"
  | "driver"
  | "mode"
  | "model"
  | "usb"
  | "host"
  | "room"
  | "remote";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface PuckRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  zone: string; // "room" | "puck" | "desk" | "far"
  photo: Photo | null;
}

export interface MapLink {
  a: string;
  b: string;
  kind: "charge" | "supply" | "radio" | "sound" | "echo" | "signal" | "call";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface PuckAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PuckRegion[];
  links: MapLink[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type MeetingPhase =
  | "charged"
  | "paired"
  | "seated"
  | "far-end"
  | "double-talk"
  | "moved"
  | "day-end";

export type Basis = "dell" | "derived" | "assumed";

// One talker, measured from where the puck is.
export interface SeatReading {
  id: string;
  label: string;
  x: number;
  y: number;
  distanceM: number;
  drrDb: number;
  alconsPct: number;
  inPickupRange: boolean;
  insideCriticalDistance: boolean;
}

export interface MeetingState {
  step: number;
  phase: MeetingPhase;
  label: string;
  description: string;
  activeRegions: string[];
  flowRegions: string[];
  roomId: string;
  puckX: number;
  puckY: number;
  seats: SeatReading[];
  pickupRangeM: number;
  criticalDistanceM: number;
  seatsTotal: number;
  seatsInsidePickupRange: number;
  seatsInsideCriticalDistance: number;
  worstSeatM: number;
  worstDrrDb: number;
  pairedDevices: number;
  connectedDevices: number;
  farEndTalking: boolean;
  aecTailMs: number;
  residualEchoDb: number;
  residualEchoLongDb: number;
  doubleTalkClippedMs: number;
  callHours: number;
  ratedWh: number;
  batteryWh: number;
  usedWh: number;
  batteryPct: number;
  charging: boolean;
  elapsedMin: number;
  cycleCost: number;
}

export interface Figure {
  id: string;
  label: string;
  value: string;
  basis: Basis;
  note: string;
}

export interface RoomRow {
  id: string;
  name: string;
  lengthM: number;
  widthM: number;
  heightM: number;
  t60S: number;
  volumeM3: number;
  surfaceM2: number;
  absorptionM2: number;
  meanAlpha: number;
  roomConstantM2: number;
  criticalDistanceM: number;
  criticalDistanceSabineM: number;
  drrAtPickupRangeDb: number;
  alconsAtPickupRangePct: number;
  residualEchoDb: number;
  residualEchoLongDb: number;
  suppressionHoldMs: number;
  suppressionHoldLongMs: number;
  table: number[]; // x, y, w, h in metres
  puckX: number;
  puckY: number;
  seats: SeatReading[];
  seatsInsidePickupRange: number;
  seatsInsideCriticalDistance: number;
}

export interface Estimate {
  id: string;
  label: string;
  value: string;
  note: string;
}

export interface RoomsResponse {
  rooms: RoomRow[];
  defaultRoom: string;
  pickupRangeM: number;
  pickupRangeIn: number;
  aecTailMs: number;
  aecTailLongMs: number;
  suppressionTargetDb: number;
  estimates: Estimate[];
  title: string;
  intro: string;
  note: string;
}

export interface MeetingResponse {
  trace: MeetingState[];
  viz?: Viz | null;
  figures: Figure[];
  figuresNote: string;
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
