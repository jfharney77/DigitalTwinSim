import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Multi-Instance GPU visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "compute"
  | "cache"
  | "memory"
  | "engine"
  | "host"
  | "power"
  | "cooling"
  | "control";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface GpuRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Sevenths of the SMs, eighths of the memory, eighths of the L2 cache.
  smSlices: number;
  memorySlices: number;
  l2Eighths: number;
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

export interface GpuAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: GpuRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type SlicePhase =
  | "whole"
  | "enable"
  | "partition"
  | "running"
  | "saturate"
  | "fault"
  | "recover"
  | "steady"
  // the uncontained-memory-error failure scenario
  | "serving"
  | "uncontained"
  | "reset"
  | "restored"
  // the shared-power-cap scenario
  | "full"
  | "capped"
  | "moved"
  | "derated";

// What one GPU instance is doing; each has its own value on every step.
export type InstancePhase =
  | "none"
  | "created"
  | "running"
  | "saturated"
  | "faulted"
  // the failure scenario only: the GPU is being reset under the instance
  | "reset";

// Work is in units of one hundredth of an SM slice; the GPU has 700. The
// cf* fields are the same demand under time-slicing.
export interface SliceState {
  step: number;
  phase: SlicePhase;
  label: string;
  description: string;
  activeRegions: string[];
  migEnabled: boolean;
  // Instance 1 first.
  instancePhases: InstancePhase[];
  processes: number[];
  demandUnits: number[];
  deliveredUnits: number[];
  deliveredTotal: number;
  cfDeliveredUnits: number[];
  cfDeliveredTotal: number;
  // Exists to be zero; the cf count is not.
  neighboursDisturbed: number;
  cfNeighboursDisturbed: number;
  idleCapacityStrandedPercent: number;
  cfIdleCapacityStrandedPercent: number;
  memorySlicesAllocated: number;
  memorySlicesFree: number;
  smSlicesAllocated: number;
  smSlicesFree: number;
  instanceMemoryGb: number[];
  memoryGbAllocated: number;
  gpuWatts: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Only on the shared-power-cap scenario's steps (backend PowerState).
  intensities?: number[];
  clockFactor?: number;
  dynamicWattsDemanded?: number;
  dynamicWattsAvailable?: number;
  powerCapWatts?: number;
  lostUnits?: number[];
  disturbedBy?: "power" | "reset" | null;
}

export interface SliceResponse {
  trace: SliceState[];
  viz?: Viz | null;
  // Leveled landing prose for the landing page (backend/app/anatomy.py).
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
  // Where the category can be tried in this twin's own UI, if anywhere.
  link: { label: string; href: string } | null;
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

// --- the lab inputs (future_enhancements/27) --------------------------------

// What a reader sets in a lab: a profile per lane ("" leaves it empty), and
// what each tenant asks for. Mirrors backend/app/models.py `Scenario`.
export interface Scenario {
  profiles: string[];
  demandUnits: number[];
  memoryGb: number[];
}

// One step of a reader's run: SliceState plus the partition it ran on.
export interface RunState extends SliceState {
  instanceProfiles: string[];
  instanceUnits: number[];
  instanceStarts: number[];
  memoryNeedGb: number[];
  outOfMemory: boolean[];
  placementErrors: number;
  unmetUnits: number;
  actor: number;
}

export interface RunSummary {
  instancesCreated: number;
  placementErrors: number;
  smSlicesAllocated: number;
  memorySlicesAllocated: number;
  tenantsAsking: number;
  tenantsServed: number;
  tenantsOutOfMemory: number;
  demandUnits: number;
  deliveredUnits: number;
  unmetUnits: number;
  idleUnits: number;
  strandedPercent: number;
  cfDeliveredUnits: number;
  neighboursDisturbed: number;
  cfNeighboursDisturbed: number;
}

// POST /api/slice: the default trace's shape, plus the inputs, the totals
// and the map relabelled for the chosen partition.
export interface RunResponse extends SliceResponse {
  trace: RunState[];
  inputs: Scenario;
  summary: RunSummary;
  anatomy: GpuAnatomy;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  explanation: string;
}

// --- the placement planner (GET and POST /api/plan) -------------------------
// Mirrors backend/app/models.py by hand; keys checked against the served JSON.

export type RefusalReason = "memory" | "sm" | "placement" | "unsupported";

export interface PlanProfile {
  name: string;
  smSlices: number;
  memorySlices: number;
  memoryGb: number;
  starts: number[];
}

export interface PlanPlacement {
  index: number;
  profile: string;
  memorySlices: number;
  smSlices: number;
  start: number | null; // null when refused
  refusal: RefusalReason | null;
  refusalText: string;
  outlineStart: number | null;
}

export interface PlanStranded {
  freeMemorySlices: number;
  freeMemoryPositions: number[];
  freeSmSlices: number;
  creatable: string[];
  refused: { profile: string; reason: RefusalReason; reasonText: string }[];
  blockedByPlacement: string[];
}

export interface PlanSide {
  placements: PlanPlacement[];
  placed: number;
  refused: number;
  memorySlicesUsed: number;
  smSlicesUsed: number;
  stranded: PlanStranded;
}

export interface PlanResponse {
  requests: string[];
  memorySlices: number;
  smSlices: number;
  verdict: "fits" | "order" | "cannot";
  verdictTitle: string;
  verdictText: string;
  firstFit: PlanSide;
  planner: PlanSide | null; // null when no arrangement fits
  cannotReason: RefusalReason | null;
  cannotText: string;
}

export interface PlanExample {
  id: string;
  label: string;
  requests: string[];
  result: PlanResponse;
}

export interface PlanOptions {
  title: string;
  intro: string;
  naiveNote: string;
  scope: string;
  supportedNote: string;
  memorySlices: number;
  smSlices: number;
  maxRequests: number;
  supportedConfigurations: number;
  profiles: PlanProfile[];
  examples: PlanExample[];
  sources: SourceLink[];
}

// --- repartition or wait (GET /api/repartition, DCI-134) --------------------
// Mirrors backend/app/models.py by hand; keys checked against the served JSON.

export interface RepartitionPlacement {
  tenant: number;
  profile: string;
  start: number;
  memorySlices: number;
  smSlices: number;
  demandUnits: number;
  deliveredUnits: number;
  kept: boolean; // the tenant holds this same instance in the layout drawn now
}

export interface RepartitionOption {
  id: string;
  placements: RepartitionPlacement[];
  layoutText: string;
  evicted: number[];
  drained: number[];
  shrunk: number[];
  deliveredUnits: number;
  gainUnits: number;
  drainLossUnits: number;
  returnLossUnits: number;
  breakEvenDrains: number;
  roundTripDrains: number;
}

export interface RepartitionAdvice {
  drainMinutes: number;
  servedMinutes: number;
  neededMinutes: number | null;
  oneWayMinutes: number | null;
  verdict: "wait" | "repartition";
  optionId: string | null;
  text: string;
}

export interface RepartitionVariant {
  id: string;
  scope: "affected" | "gpu";
  shrink: boolean;
  options: RepartitionOption[];
  otherOptions: number;
  advice: RepartitionAdvice[];
}

export interface RepartitionResponse {
  title: string;
  intro: string;
  saturateNote: string;
  modelNote: string;
  drainNote: string;
  scopeNote: string;
  shrinkNote: string;
  placementsNote: string;
  scopeLabel: string;
  shrinkLabel: string;
  explain: Explain;
  memorySlices: number;
  tenants: number[];
  demandUnits: number[];
  demandAfterUnits: number[];
  current: RepartitionPlacement[];
  deliveredUnits: number;
  queuedUnits: number;
  backlogMinutes: number;
  drainMinutesDefault: number;
  drainMinutesMin: number;
  drainMinutesMax: number;
  variants: RepartitionVariant[];
  sources: SourceLink[];
}
