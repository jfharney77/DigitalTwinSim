import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the NVIDIA DLSS pixel-ledger visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "engine"
  | "input"
  | "render"
  | "buffer"
  | "model"
  | "history"
  | "pacing"
  | "compute"
  | "memory"
  | "display"
  | "rendered"
  | "upscaled"
  | "generated"
  | "slots"
  | "sample";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface PipelineRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // "pc", "gpu", "display" or "ledger". The renderer outlines the GPU and
  // the ledger from this field.
  zone: string;
  photo: Photo | null;
}

// A connection between two regions; `path` is what it carries.
export interface Wire {
  a: string;
  b: string;
  path: "frames" | "data" | "input" | "control" | "compute";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface PipelineAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PipelineRegion[];
  wires: Wire[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Optional: paths the moving markers follow (backend twinkit.flow).
  flowPaths?: FlowPathData[];
}

export type PixelPhase =
  | "native"
  | "render"
  | "upscale"
  | "generate"
  | "pace"
  | "display"
  | "latency"
  | "cost"
  | "shift"
  // the input-starved failure scenario
  | "steady"
  | "heavier"
  | "ceiling"
  | "starved"
  // the fixed-share what-if
  | "share-0"
  | "share-20"
  | "share-40"
  | "share-60";

export interface PixelState {
  step: number;
  phase: PixelPhase;
  label: string;
  description: string;
  activeRegions: string[];
  renderWidthPx: number;
  renderHeightPx: number;
  outputWidthPx: number;
  outputHeightPx: number;
  frameMultiplier: number;
  upscaling: boolean;
  generating: boolean;
  paced: boolean;
  onPanel: boolean;
  renderedFrames: number;
  generatedFrames: number;
  framesOut: number;
  displaySlots: number;
  slotsPerFrame: number;
  renderedPixels: number;
  upscaledPixels: number;
  generatedPixels: number;
  displayedPixels: number;
  pixelsUnaccounted: number;
  panelPixelsPerSecond: number;
  pixelsShortOfPanel: number;
  renderedShareNum: number;
  renderedShareDen: number;
  renderedPixelShare: number;
  inputSampleHz: number;
  displayedHz: number;
  inputIntervalMs: number;
  displayIntervalMs: number;
  holdBackIntervals: number;
  holdBackMs: number;
  cfInputIntervalMs: number;
  renderUs: number;
  upscaleUs: number;
  generateUs: number;
  unspentUs: number;
  modelVramMb: number;
  cfNativeFps: number;
  frameRateMultiple: number;
  pixelMultiple: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface ModeRow {
  id: string;
  label: string;
  renderWidthPx: number;
  renderHeightPx: number;
  frameMultiplier: number;
  renderedFrames: number;
  renderedPixels: number;
  upscaledPixels: number;
  generatedPixels: number;
  displayedPixels: number;
  shareNum: number;
  shareDen: number;
  inputSampleHz: number;
  holdBackMs: number;
  basis: string;
}

export interface SpeedupRow extends ModeRow {
  speedupVsNative: number;
}

// GET /api/fixedshare: the mode comparison with part of the frame fixed.
export interface FixedShareResponse {
  title: string;
  note: string;
  basis: string;
  columns: {
    fixedShare: number;
    nativeMs: number;
    nativeFps: number;
    rows: SpeedupRow[];
  }[];
}

export interface LadderRow {
  multiplier: number;
  renderedFps: number;
  cardFps: number;
  panelLimited: boolean;
  framesShown: number;
  addedWaitMs: number;
  framesAdded: number;
  readsLost: number;
  costEstimated: boolean;
}

export interface SceneLadder {
  scene: string;
  renderMs: number;
  nativeFps: number;
  rows: LadderRow[];
  note: string;
}

export interface LadderTable {
  title: string;
  // Shown beside the latency step.
  pointer: string;
  basis: string;
  scenes: SceneLadder[];
}

export interface PixelsResponse {
  trace: PixelState[];
  viz?: Viz | null;
  outputWidthPx: number;
  outputHeightPx: number;
  outputFramePixels: number;
  panelHz: number;
  panelPixelsPerSecond: number;
  modes: ModeRow[];
  multipliers?: LadderTable | null;
  // Leveled landing prose for the pixels page (backend/app/anatomy.py).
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

// One trace this twin can play: the happy path or its failure scenario.
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  holds: string;
  basis: string;
  sources: SourceLink[];
}

// GET /api/pacing (DCI-353): the pace step with a render-time wobble.
// Every figure is an estimate from the twin's own model.
export interface PacingMetrics {
  latencyMs: number;
  judderMs: number;
  p99Ms: number;
  judderPx: number;
  droppedShare: number;
  shownPerS: number;
}

export interface PacingRow {
  id: string;
  label: string;
  pacer: string;
  multiplier: number;
  meanMs: number;
  cv: number;
  utilisation: number;
  vrr: PacingMetrics;
  fixed: PacingMetrics;
  basis: string;
}

export interface PacingPoint {
  cv: number;
  latencyMs: number;
  judderMs: number;
  droppedShare: number;
}

export interface PacingCurve {
  id: string;
  label: string;
  points: PacingPoint[];
}

export interface PacingCheck {
  id: string;
  label: string;
  formula: string;
  closed: number;
  simulated: number;
  unit: string;
  difference: number;
  note: string;
}

export interface PacingRunLength {
  frames: number;
  everyMs: number;
  shortMs: number;
}

export interface PacingInputs {
  multiplier: number;
  renderMs: number;
  upscaleMs: number;
  generateMs: number;
  meanMs: number;
  renderedPerS: number;
  shownPerS: number;
  panelHz: number;
  slotMs: number;
  utilisation: number;
  holdBackIntervals: number;
  holdBackMs: number;
  cv: number;
  alpha: number;
  planShort: number;
  capFps: number;
  seed: number;
  frames: number;
  warmup: number;
  panPxPerS: number;
}

export interface PacingResponse {
  title: string;
  intro: string;
  lessons: string[];
  runLengthNote: string;
  assumptions: string;
  inputs: PacingInputs;
  rows: PacingRow[];
  curves: PacingCurve[];
  checks: PacingCheck[];
  runLengths: PacingRunLength[];
  correlated: PacingPoint[];
  sources: { label: string; url: string }[];
}
