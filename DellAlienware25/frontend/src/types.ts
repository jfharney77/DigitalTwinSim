import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Alienware 25 320Hz twin. These mirror backend/app/models.py
// (snake_case there, camelCase on the wire).

export type RegionKind =
  | "source"
  | "videolink"
  | "videoin"
  | "controller"
  | "scaler"
  | "panel"
  | "backlight"
  | "peripheral"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface LinkRegion {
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

export interface LinkAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: LinkRegion[];
  wires: Wire[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type LinkPhase =
  | "standby"
  | "hdmi_plug"
  | "hdmi_ask_320"
  | "hdmi_standard_blank"
  | "hdmi_255"
  | "dp_plug"
  | "dp_320"
  | "dp_ten_bit";

export interface LinkState {
  step: number;
  phase: LinkPhase;
  label: string;
  description: string;
  activeRegions: string[];
  input: "none" | "displayport" | "hdmi";
  portCeilingMhz: number;
  requestedRefreshHz: number;
  requestedBits: number;
  requestedClockMhz: number;
  requestedUsePct: number;
  refreshHzDelivered: number;
  bitsPerColour: number;
  pixelClockMhz: number;
  linkUsePct: number;
  streamGbps: number;
  linkGbps: number;
  vTotal: number;
  vBlankLines: number;
  vBlankMs: number;
  lineTimeUs: number;
  midScreenMs: number;
  activeScanMs: number;
  timingBasis: string;
  wallWatts: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface ModeRow {
  id: string;
  label: string;
  port: string;
  refreshHz: number;
  bitsPerColour: number;
  vTotal: number;
  vBlankLines: number;
  pixelClockMhz: number;
  linkUsePct: number;
  fits: boolean;
  lineTimeUs: number;
  midScreenMs: number;
  basis: string;
}

export interface Limits {
  hdmiCeilingMhz: number;
  dpPayloadGbps: number;
  hdmiMaxHzReducedBlanking: number;
  dpMaxHz8bit: number;
  dpMaxHz10bit: number;
  hdmi255MaxBlankLines: number;
  hdmi255MaxBlankMs: number;
  hdmi255SavesMs: number;
  dp320SavesMs: number;
}

export interface LinkResponse {
  trace: LinkState[];
  viz?: Viz | null;
  modes: ModeRow[];
  limits: Limits;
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
