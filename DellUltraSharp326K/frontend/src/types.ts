import type { Viz } from "@twinsim/twin-ui";
// Wire types for the UltraSharp 32 6K twin. These mirror backend/app/models.py
// (snake_case there, camelCase on the wire).

export type RegionKind =
  | "source"
  | "videolink"
  | "videoin"
  | "controller"
  | "scaler"
  | "panel"
  | "backlight"
  | "camera"
  | "peripheral"
  | "power"
  | "user";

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
  // "desk", "cable", "chair" or "monitor". The renderer outlines the monitor from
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

export type ChairPhase =
  | "standby"
  | "link_thunderbolt"
  | "link_mini_dp"
  | "lean_in"
  | "pixels_vanish"
  | "arms_length"
  | "desk"
  | "lean_back"
  | "far"
  | "scaling";

export interface ChairState {
  step: number;
  phase: ChairPhase;
  label: string;
  description: string;
  activeRegions: string[];
  input: "none" | "thunderbolt" | "mini-dp";
  linkGbps: number;
  streamGbps: number;
  streamPctOfLink: number;
  compressedOnThisInput: "n/a" | "yes" | "no";
  refreshHz: number;
  bitsPerColour: number;
  viewerDistanceMm: number;
  arcminPerPixel: number;
  pixelsPerDegree: number;
  ppdFourK: number;
  ppdFiftyTwo: number;
  resolvablePixels: boolean;
  resolvableFourK: boolean;
  resolvableFiftyTwo: boolean;
  wallWatts: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface PanelRow {
  id: string;
  label: string;
  model: string;
  pitchMm: number;
  ppi: number;
  megapixels: number;
  vanishMm: number;
  vanishIn: number;
  ppdNear: number;
  ppdDesk: number;
  ppdBack: number;
  onWatts: number;
  wattsPerMegapixel: number;
  source: string;
}

export interface LinkRow {
  id: string;
  label: string;
  input: string;
  linkLabel: string;
  linkGbps: number;
  refreshHz: number;
  bitsPerColour: number;
  streamGbps: number;
  usePct: number;
  fitsUncompressed: boolean;
  guideSays: string;
  guideNeedsDsc: boolean | null;
}

export interface Scaling {
  logicalWidth: number;
  logicalHeight: number;
  physicalPerLogical: number;
  fourKIntegerWidth: number;
  fourKIntegerHeight: number;
  fourKFractionalWidth: number;
  fourKFractionalHeight: number;
  workspaceRatio: number;
  logicalPpdDesk: number;
}

export interface Distances {
  nearMm: number;
  deskMm: number;
  backMm: number;
  referencePpd: number;
}

export interface ChairResponse {
  trace: ChairState[];
  viz?: Viz | null;
  panels: PanelRow[];
  links: LinkRow[];
  scaling: Scaling;
  distances: Distances;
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
