import type { Viz } from "@twinsim/twin-ui";
// Wire types for the G-SYNC visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "render"
  | "buffer"
  | "timing"
  | "policy"
  | "link"
  | "scaler"
  | "history"
  | "tcon"
  | "panel"
  | "backlight";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ChainRegion {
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

export interface ChainAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ChainRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type FramePhase =
  | "idle"
  | "matched"
  | "uneven"
  | "low"
  | "ceiling"
  | "pulsar"
  // The below-the-floor failure scenario's own steps.
  | "falling"
  | "crossing"
  | "held"
  | "deep"
  // the blur-cliff scenario
  | "sharp"
  | "straddle"
  | "smeared";

export type Band = "in" | "below" | "above";

// One way of presenting the frames, totalled to the end of a step.
// elapsedTicks === renderTicks + waitTicks, exactly.
export interface PathTotals {
  frames: number;
  tornFrames: number;
  waitTicks: number;
  msWaited: number;
  renderTicks: number;
  elapsedTicks: number;
  elapsedMs: number;
  scans: number | null;
  repeatScans: number | null;
  stepTornFrames: number;
  stepWaitTicks: number;
  stepMsWaited: number;
  stepWorstWaitMs: number;
}

export interface FrameRecord {
  index: number;
  renderTicks: number;
  renderMs: number;
  band: Band;
  tearFraction: number | null;
  vsyncWaitTicks: number;
  variableWaitTicks: number;
  variableRepeats: number;
  variableIntervalTicks: number;
  strobed: boolean;
  // Persistence blur, pixels: as shown, and the same frame held.
  blurPx: number;
  heldBlurPx: number;
}

export interface FramesState {
  blurPx: number;
  heldBlurPx: number;
  step: number;
  phase: FramePhase;
  label: string;
  description: string;
  activeRegions: string[];
  framesRendered: number;
  stepFrames: number;
  stepSlowestFps: number;
  stepFastestFps: number;
  framesInRange: number;
  framesBelowRange: number;
  framesAboveRange: number;
  // The hero counters: in-range frames on the variable-refresh path.
  tornFrames: number;
  msWaitedForRefresh: number;
  fixedTearing: PathTotals;
  fixedVsync: PathTotals;
  variable: PathTotals;
  repeatedScans: number;
  repeatCollisions: number;
  msWaitedOutsideRange: number;
  tornFramesIfCeilingTears: number;
  pulsarEnabled: boolean;
  strobedScans: number;
  strobedTicks: number;
  backlightOnTicks: number;
  frames: FrameRecord[];
  elapsedMs: number;
  durationMs: number;
  cycleCost: number;
}

export interface FixedRefreshRow {
  refreshHz: number;
  periodMs: number;
  tornFrames: number;
  msWaited: number;
  worstWaitMs: number;
}

export interface FramesResponse {
  trace: FramesState[];
  viz?: Viz | null;
  ticksPerSecond: number;
  maxRefreshHz: number;
  minRefreshHz: number;
  pulsarMinHz: number;
  scanTicks: number;
  holdTicks: number;
  pulseDutyPercent: number;
  fixedRefreshTable: FixedRefreshRow[];
  // Leveled landing prose for the frames page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
}

// One trace this twin can play (GET /api/scenarios).
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  // What is documented and what is this twin's reading.
  basis: string;
  sources: SourceLink[];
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

// --- the lab inputs (future_enhancements/27) --------------------------------

// What a reader sets in a lab: the panel's variable-refresh range, a
// frame-rate cap (0 is none) and how many frames of each kind the GPU
// produces. Mirrors backend/app/models.py `Scenario`, which enforces it.
export interface Scenario {
  minRefreshHz: number;
  maxRefreshHz: number;
  frameCapFps: number;
  matchedFrames: number;
  unevenFrames: number;
  lowFrames: number;
  fastFrames: number;
  pulsarFrames: number;
}

// A reader's run, totalled on the variable-refresh path.
export interface RunSummary {
  frames: number;
  framesInRange: number;
  framesBelowRange: number;
  framesAboveRange: number;
  repeatedScans: number;
  repeatCollisions: number;
  msWaitedOutsideRange: number;
  worstWaitMs: number;
  strobedFrames: number;
  elapsedMs: number;
  framesPerSecond: number;
  fixedTornFrames: number;
  fixedMsWaited: number;
  fastestFps: number;
  slowestFps: number;
}

// POST /api/frames: the default trace's shape, plus the inputs, the totals
// and the choices the inputs accept.
export interface RunResponse extends FramesResponse {
  inputs: Scenario;
  summary: RunSummary;
  minHzChoices: number[];
  maxHzChoices: number[];
  capFpsChoices: number[];
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  explanation: string;
}

// GET /api/blur: what the smear strip is drawing.
export interface BlurModel {
  speedPxPerS: number;
  formula: string;
  title: string;
  note: string;
  limits: string;
}

// GET /api/overdrive: what the overdrive strip is drawing.
export interface OverdriveFrame {
  index: number;
  holdMs: number;
  expectedHoldMs: number | null;
  drive: number;
  clipped: boolean;
  errorPercent: number;
}

export interface OverdrivePolicyRun {
  policy: "off" | "fixed" | "variable";
  label: string;
  worstPercent: number;
  worstFrame: number | null;
  frames: OverdriveFrame[];
}

export interface OverdriveModel {
  tauMs: number;
  transition: "mid" | "full";
  startLevel: number;
  targetLevel: number;
  tunedHoldMs: number;
  policies: OverdrivePolicyRun[];
  title: string;
  note: string;
  limits: string;
  sources: { label: string; url: string }[];
}

// GET /api/lcresponse (DCI-313): a VA cell from its director equation.
export interface LcTransition {
  start: number;
  end: number;
  ms: number;
}

export interface LcOverdriven {
  start: number;
  end: number;
  volts: number;
  lands: boolean;
  residualPercent: number;
  ms: number | null;
}

export interface LcHeld {
  start: number;
  end: number;
  target: number;
  reached: number;
  voltsShort: number;
  voltsLong: number;
}

export interface LcVrr {
  start: number;
  end: number;
  target: number;
  shortTableMiss: number;
  oneTableVolts: number;
  oneTableMiss: number;
  twoTableMiss: number;
  lineMiss: number;
  threePointMiss: number;
}

export interface LcCeiling {
  start: number;
  end: number;
  lands: boolean;
  volts: number;
  residualPercent: number;
}

export interface LcRefinement {
  key: string;
  label: string;
  thresholdVolts: number;
  darkGreyVolts: number;
  whiteVolts: number;
  darkRiseMs: number;
  fullRiseMs: number;
  fullFallMs: number;
  heldReached: number;
}

export interface LcResponseModel {
  title: string;
  note: string;
  limits: string;
  shortHz: number;
  longHz: number;
  ceilingHz: number;
  thresholdVolts: number;
  elasticTimeMs: number;
  darkGreyTimeConstantMs: number;
  levels: number[];
  levelVolts: number[];
  levelPercentOfWhite: number[];
  constants: { name: string; value: string }[];
  plain: LcTransition[];
  overdriven: LcOverdriven[];
  held: LcHeld[];
  vrr: LcVrr[];
  ceiling: LcCeiling[];
  refinements: LcRefinement[];
  curveShort: number[][];
  curveLong: number[][];
  sources: { label: string; url: string }[];
}

// GET /api/lcsettle (DCI-313): each frame as one grey step on the VA cell.
export type LcSettleTransition = "0-63" | "63-127" | "0-255" | "255-0";
export type LcSettlePolicy = "off" | "fixed" | "variable";

export interface LcSettleFrame {
  index: number;
  holdMs: number;
  expectedHoldMs: number | null;
  volts: number;
  clipped: boolean;
  persistenceMs: number;
  pixelSettleMs: number;
  settledInHold: boolean;
  overshootOfWhite: number;
  atNextScanOfWhite: number;
  blurPx: number;
  blurWithSettlePx: number;
}

export interface LcSettlePolicyRun {
  policy: LcSettlePolicy;
  label: string;
  framesSettledInHold: number;
  worstSettleMs: number;
  worstSettleFrame: number | null;
  worstOvershootOfWhite: number;
  worstOvershootFrame: number | null;
  frames: LcSettleFrame[];
}

export interface LcSettleModel {
  scenario: string;
  transition: LcSettleTransition;
  start: number;
  end: number;
  startOfWhite: number;
  targetOfWhite: number;
  speedPxPerS: number;
  transitions: LcSettleTransition[];
  policies: LcSettlePolicyRun[];
  title: string;
  note: string;
  limits: string;
  sources: { label: string; url: string }[];
}

// GET /api/lcfit (DCI-313): the director model against a measured matrix.
export interface LcFitCell {
  start: number;
  end: number;
  measuredMs: number;
  fittedMs: number;
  publishedMs: number;
  fittedErrorPercent: number;
}

export interface LcFitModel {
  title: string;
  note: string;
  limits: string;
  levels: number;
  transitions: number;
  withinPercent: number;
  fittedWithin: number;
  publishedWithin: number;
  fittedRmsPercent: number;
  publishedRmsPercent: number;
  measuredThresholdVolts: number;
  fittedThresholdVolts: number;
  publishedThresholdVolts: number;
  params: { name: string; paper: string; fitted: string }[];
  cells: LcFitCell[];
  misses: LcFitCell[];
  sources: SourceLink[];
}
