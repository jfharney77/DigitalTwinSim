import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dell 27 Plus 4K twin. These mirror backend/app/models.py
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
  | "unplugged"
  | "hotplug"
  | "edid"
  | "train"
  | "request"
  | "refuse"
  | "eight_bit"
  | "sixty_hz"
  | "hdmi_plug"
  | "hdmi_rate";

export interface LinkState {
  step: number;
  phase: LinkPhase;
  label: string;
  description: string;
  activeRegions: string[];
  input: "none" | "displayport" | "hdmi";
  requestedRefreshHz: number;
  requestedBits: number;
  chroma: string;
  gbpsNeeded: number;
  linkGbps: number;
  shareOfLink: number;
  refreshHzDelivered: number;
  colourDepthBitsDelivered: number;
  depthEstablished: boolean;
  gbpsDelivered: number;
  wallWatts: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface ModeRow {
  id: string;
  label: string;
  activeGbps: number;
  gbps: number;
  shareOfDp14: number;
  fits: boolean;
  timing: string;
}

export interface FrlRow {
  label: string;
  payloadGbps: number;
  fits8: boolean;
  fits10: boolean;
}

export interface LinkResponse {
  trace: LinkState[];
  viz?: Viz | null;
  dp14Gbps: number;
  modes: ModeRow[];
  timings: ModeRow[];
  frlRates: FrlRow[];
  maxClock8bitMhz: number;
  introTitle: string;
  intro: string;
}

export interface ChromaStrip {
  id: string;
  label: string;
  width: number;
  height: number;
  source: string[];
  received: string[];
  error: number[];
  maxError: number;
  changedPixels: number;
  maxLumaShiftUnclipped: number;
  maxLumaShiftClipped: number;
  description: string;
  takeaway: string;
}

export interface ChromaResponse {
  strips: ChromaStrip[];
  lumaWidth: number;
  lumaHeight: number;
  chromaWidth: number;
  chromaHeight: number;
  lumaPpi: number;
  chromaPpiHorizontal: number;
  summary: string;
  offered: string;
  method: string;
  displayNote: string;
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
