import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerProtect One visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "ghost"
  | "control"
  | "access"
  | "insight"
  | "lifecycle"
  | "orchestration"
  | "storageunit"
  | "storage"
  | "lock"
  | "boost"
  | "asset"
  | "thirdparty"
  | "platform";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface PlatformRegion {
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

export interface PlatformAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PlatformRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PolicyPhase =
  | "racked"
  | "setup"
  | "identity"
  | "assets"
  | "policy"
  | "provision"
  | "protect"
  | "open"
  | "watch"
  | "change"
  | "update"
  | "steady";

export interface PolicyState {
  step: number;
  phase: PolicyPhase;
  label: string;
  description: string;
  activeRegions: string[];
  controlPlanes: number;
  consolesTouched: number;
  manualHandoffs: number;
  cfConsoles: number;
  cfHandoffs: number;
  assetsDiscovered: number;
  assetsProtected: number;
  policiesDefined: number;
  policyRevision: number;
  storageUnits: number;
  thirdPartyWriters: number;
  anomaliesFlagged: number;
  elapsedMinutes: number;
  cycleCost: number;
}

// One place where two separately deployed products meet (backend/app/engine.py).
export interface Seam {
  id: string;
  phase: PolicyPhase;
  title: string;
  separately: string;
  here: string;
  // The two map regions the seam joins (DCI-371).
  regions: [string, string];
}

export interface PolicyResponse {
  trace: PolicyState[];
  viz?: Viz | null;
  seams: Seam[];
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

// GET /api/counterfactual: the other design as a map, for the side-by-side
// view. Same regions in the same places, roles swapped.
export interface Counterfactual {
  baseTitle: string;
  title: string;
  note: string;
  captions: string[];
  anatomy: PlatformAnatomy;
  litWith: Record<string, string[]>;
}

// DCI-179: GET /api/update-window.
export interface UpdatePlan {
  id: string;
  label: string;
  windowMin: number;
  bestStart: string;
  bestBreached: number;
  bestInterrupted: number;
  worstBreached: number;
  worstInterrupted: number;
  staggeredBreaches: number;
}

export interface UpdatePolicy {
  name: string;
  count: number;
  periodMin: number;
  rpoMin: number;
  runMin: number;
  longestInvisibleWindowMin: number;
  hiddenFromCombined: boolean;
}

export interface UpdateWindowResponse {
  schedulerMin: number;
  storeMin: number;
  combinedMin: number;
  policies: UpdatePolicy[];
  plans: UpdatePlan[];
  rule: string;
  note: string;
  source: { label: string; url: string };
}

export interface HistoryBand {
  rule: "old" | "new";
  fromAge: number;
  toAge: number;
  writtenDays: number;
  keptDays: number;
}

export interface HistoryDay {
  day: number;
  count: number;
  oldestAge: number;
  bands: HistoryBand[];
}

export interface HistoryPlan {
  id: string;
  label: string;
  oldDays: number;
  newDays: number;
  extendExisting: boolean;
  metDay: number | null;
  caption: string;
  days: HistoryDay[];
}

export interface HistoryResponse {
  requiredDays: number;
  horizon: number;
  stepSentence: string;
  plans: HistoryPlan[];
  note: string;
  sources: { label: string; url: string }[];
}

// DCI-373: GET /api/week.
export interface WeekLimiter {
  assetId: string;
  kind: string;
  kindLabel: string;
  sizeGb: number;
  what: "full" | "slice" | "incremental";
  jobH: number;
}

export interface WeekNight {
  night: number;
  name: string;
  fulls: number;
  fullGb: number;
  jobs: number;
  makespanH: number;
  workBoundH: number;
  jobBoundH: number;
  binding: "work" | "longest-job";
  limiter: WeekLimiter;
  gapH: number;
  overWindowH: number;
}

export interface WeekPlan {
  id: string;
  mode: string;
  schedule: string;
  assignment: number[];
  nights: WeekNight[];
  busiestH: number;
  quietestH: number;
  busiestNight: number;
  floorH: number;
  floorWorkH: number;
  floorJobH: number;
  floorBinding: "work" | "longest-job";
  floorLimiter: WeekLimiter;
  gapH: number;
  atFloor: boolean;
  fitsWindow: boolean;
  swapsAccepted: number;
  swapEvaluations: number;
  stoppedBy: string;
}

export interface WeekMode {
  id: string;
  label: string;
  basis: string;
  fullKinds: string[];
  slicing: boolean;
  fulls: number;
  fullTb: number;
}

export interface WeekKind {
  id: string;
  label: string;
  plural: string;
  count: number;
  totalGb: number;
  largestGb: number;
  changePct: number;
  splittable: boolean;
  foreverIncremental: boolean;
}

export interface WeekResponse {
  streams: number;
  gbPerHour: number;
  sliceGb: number;
  windowH: number;
  grahamFactor: number;
  nights: string[];
  totalTb: number;
  incrementalTb: number;
  kinds: WeekKind[];
  assets: { id: string; kind: string; sizeGb: number }[];
  modes: WeekMode[];
  schedules: { id: string; label: string }[];
  plans: WeekPlan[];
  rule: string;
  note: string;
  sources: { label: string; url: string }[];
}
