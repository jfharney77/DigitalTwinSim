import type { Viz } from "@twinsim/twin-ui";
// Wire types for the UltraSharp 52 hub-monitor visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "source"
  | "cable"
  | "videolink"
  | "usblink"
  | "thunderbolt"
  | "videoin"
  | "usbup"
  | "scaler"
  | "kvm"
  | "panel"
  | "backlight"
  | "hub"
  | "peripheral"
  | "network"
  | "sensor"
  | "power";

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
  // "desk", "cable" or "monitor". The renderer outlines the monitor from
  // this field.
  zone: string;
  photo: Photo | null;
}

// A connection between two regions; `path` is what it carries.
export interface Wire {
  a: string;
  b: string;
  path: "all" | "video" | "usb" | "power";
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
  wires: Wire[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type DeskPhase =
  | "standby"
  | "attach"
  | "display"
  | "hub"
  | "second"
  | "split"
  | "kvm"
  | "four"
  | "chain"
  | "roam"
  | "steady";

export type Layout = "none" | "1x1" | "2x1" | "2x2";

export interface SourceState {
  id: string;
  label: string;
  input: "thunderbolt" | "displayport" | "hdmi";
  connected: boolean;
  shown: boolean;
  cables: number;
  regionWidthPx: number;
  regionHeightPx: number;
  pixels: number;
  rawGbps: number;
  linkGbps: number;
  compressionNeeded: number;
  hasKeyboard: boolean;
  chargeWatts: number;
}

export interface DeskState {
  step: number;
  phase: DeskPhase;
  label: string;
  description: string;
  activeRegions: string[];
  docksOnDesk: number;
  extraMonitors: number;
  keyboardsOnDesk: number;
  cfMonitors: number;
  cfDocks: number;
  cfKeyboards: number;
  sourcesConnected: number;
  sourcesShown: number;
  layout: Layout;
  cablesToMonitor: number;
  pixelsAssigned: number;
  // panel region id -> source id
  regionOwners: Record<string, string>;
  kvmOwner: string | null;
  pdContractWatts: number;
  displayWatts: number;
  hostWatts: number;
  downstreamWatts: number;
  lossWatts: number;
  wallWatts: number;
  sources: SourceState[];
  elapsedMs: number;
  cycleCost: number;
}

export interface LayoutRow {
  layout: string;
  label: string;
  regions: number;
  regionWidthPx: number;
  regionHeightPx: number;
  pixelsEach: number;
  pixelsTotal: number;
  diagonalInches: number;
  rawGbps: number;
  dp14Compression: number;
  basis: string;
}

export interface DeskResponse {
  trace: DeskState[];
  viz?: Viz | null;
  panelWidthPx: number;
  panelHeightPx: number;
  panelPixels: number;
  refreshHz: number;
  pdWatts: number;
  maxWallWatts: number;
  layouts: LayoutRow[];
  // Leveled landing prose for the desk page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
}

export type MonitorId = "u5226kw" | "u3225qe";

export interface PowerPart {
  id: string;
  label: string;
  watts: number;
}

export interface MonitorFigure {
  field: string;
  says: string;
  source: string;
  url: string | null;
}

export interface MonitorInfo {
  id: MonitorId;
  name: string;
  short: string;
  diagonalInches: number;
  widthPx: number;
  heightPx: number;
  refreshHz: number;
  operatingWatts: number;
  maxWatts: number;
  standbyWatts: number;
  pdUpWatts: number;
  pdDownWatts: number;
  wattsPerMegapixel: number;
  maxOverTypical: number;
  maxLessPassedOnWatts: number;
  powerSplit: PowerPart[];
  activeGbpsFullPanel: number;
  dp14Gbps: number;
  figures: MonitorFigure[];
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

// The panel from the seat (backend/app/viewing.py).
export interface EdgeView {
  xMm: number;
  zMm: number;
  azimuthDeg: number;
  rangeMm: number;
  incidenceDeg: number;
  widthRatio: number;
  heightRatio: number;
}

export interface RegionView {
  label: string;
  firstColumnPx: number;
  lastColumnPx: number;
  meanWidthRatio: number;
  meanHeightRatio: number;
  worstWidthRatio: number;
  worstHeightRatio: number;
  fromXMm: number;
  fromZMm: number;
  toXMm: number;
  toZMm: number;
}

export interface ScreenView {
  radiusMm: number | null;
  fieldDeg: number;
  edge: EdgeView;
  outline: [number, number][];
  layouts: { layout: string; regions: RegionView[] }[];
}

export interface SeatView {
  distanceMm: number;
  screen: ScreenView;
  flat: ScreenView | null;
}

export interface ViewingResponse {
  monitor: MonitorId;
  defaultDistanceMm: number;
  widthMm: number;
  radiusIsAssumed: boolean;
  intro: string;
  shapeNote: string;
  assumption: string;
  seat: SeatView;
  seats: SeatView[];
}
