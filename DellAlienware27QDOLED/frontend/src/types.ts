import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Alienware 27 4K QD-OLED twin. These mirror
// backend/app/models.py (snake_case there, camelCase on the wire).

export type RegionKind =
  | "gpu"
  | "videolink"
  | "videoin"
  | "controller"
  | "panel"
  | "heatsink"
  | "vent"
  | "power"
  | "pixels";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface Region {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // "desk", "cable", "monitor" or "compare". The renderer outlines the
  // monitor from this field.
  zone: string;
  photo: Photo | null;
  // Only on the two pixel strips: Dell's pixel pitch and refresh rate.
  pitchMm: number | null;
  hz: number | null;
}

// A connection between two regions; `path` is what it carries.
export interface Wire {
  a: string;
  b: string;
  path: "video" | "power";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface Anatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: Region[];
  wires: Wire[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PanPhase = "still" | "slow" | "crossover" | "fast" | "whip";
export type Limit = "pixel" | "motion" | "both";

// One speed of one pan, on both monitors at once.
export interface PanState {
  step: number;
  phase: PanPhase;
  label: string;
  description: string;
  activeRegions: string[];
  speedMmS: number;
  screenWidthsPerS: number;
  qMotionMm: number;
  dMotionMm: number;
  qDetailMm: number;
  dDetailMm: number;
  qLimit: Limit;
  dLimit: Limit;
  detailRatio: number;
  // "aw2725q", "aw2725d" or "tie".
  winner: string;
  ruleWinner: string;
  detailWinnerMatchesRule: boolean;
  wrongCalls: number;
  gtgSmearMm: number;
  qPixelsPerS: number;
  dPixelsPerS: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface PanelRow {
  id: string;
  model: string;
  name: string;
  widthPx: number;
  heightPx: number;
  hz: number;
  pitchMm: number;
  ppi: number;
  widthMm: number;
  arcminuteMm: number;
  thresholdMmS: number;
  motionAtOneWidthMm: number;
  pixelsPerS: number;
  operatingW: number;
  maxW: number;
  priceUsd: number;
  url: string;
}

export interface LinkRow {
  id: string;
  panel: string;
  clockBasis: string;
  clockLabel: string;
  clockIsEstimate: boolean;
  clockMhz: number;
  port: string;
  portLabel: string;
  bitsPerColour: number;
  gbps: number;
  capacityGbps: number;
  share: number;
  fits: boolean;
  maxBitsPerPixel: number;
  gbpsAtDscMax: number;
  fitsWithDsc: boolean;
  dellSays: string;
}

export interface PanResponse {
  trace: PanState[];
  viz?: Viz | null;
  panels: PanelRow[];
  links: LinkRow[];
  crossoverMmS: number;
  fastBlurRatio: number;
  pixelRatio: number;
  stillRatio: number;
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
