import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Dynamo-Triton visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "client"
  | "frontend"
  | "queue"
  | "batcher"
  | "instance"
  | "gpu"
  | "baseline"
  | "config"
  | "metrics";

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
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type BatchPhase =
  | "idle"
  | "load"
  | "lone"
  | "stream"
  | "backlog"
  | "burst"
  | "drain"
  | "done"
  // The queue-overflows scenario's phases.
  | "armed"
  | "surge"
  | "filling"
  | "overflow"
  | "shedding"
  | "closed";

export interface BatchState {
  // ModelQueuePolicy.max_queue_size for the trace: the failure scenario,
  // or a lab run that sets one. Absent or null when there is no limit.
  queueLimit?: number | null;
  step: number;
  phase: BatchPhase;
  label: string;
  description: string;
  activeRegions: string[];
  arrived: number;
  // Dynamic batching.
  served: number;
  executing: number;
  queued: number;
  // The hero counters: both exist to be 0.
  requestsDropped: number;
  maxQueueDelayExceeded: number;
  batchesRun: number;
  batchOnGpu: number;
  gpuBusyUs: number;
  maxLatencyUs: number;
  maxQueueWaitUs: number;
  maxBatcherHoldUs: number;
  // The same model with batching off.
  singleServed: number;
  singleExecuting: number;
  singleQueued: number;
  singleRequestsDropped: number;
  singleGpuBusyUs: number;
  singleMaxLatencyUs: number;
  elapsedUs: number;
  elapsedMs: number;
  cycleCost: number;
}

export interface ModelSettings {
  maxBatchSize: number;
  maxQueueDelayUs: number;
  instanceCount: number;
  execBaseUs: number;
  execPerItemUs: number;
  loneRequests: number;
  streamRequests: number;
  streamSpacingUs: number;
  burstRequests: number;
  totalRequests: number;
}

export interface BatchRecord {
  id: number;
  dispatchUs: number;
  size: number;
  execUs: number;
  oldestWaitUs: number;
  reason: string;
}

// One configuration's totals over the whole arrival sequence.
export interface ComparisonRow {
  id: string;
  name: string;
  setting: string;
  served: number;
  dropped: number;
  executions: number;
  gpuBusyUs: number;
  loneLatencyUs: number;
  streamMaxLatencyUs: number;
  burstMaxLatencyUs: number;
  streamThroughputPerS: number;
  maxBatcherHoldUs: number;
  maxQueueWaitUs: number;
}

export interface BatchResponse {
  // Present only on a failure scenario's response.
  scenario?: ScenarioInfo;
  trace: BatchState[];
  viz?: Viz | null;
  settings: ModelSettings;
  batches: BatchRecord[];
  // The same arrivals with batching off (DCI-281).
  singleBatches: BatchRecord[];
  comparison: ComparisonRow[];
  configText: string;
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

// One trace the twin can play, as GET /api/scenarios lists it.
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  whatFails: string;
  whatHolds: string;
  basis: string;
  sources: SourceLink[];
}

// GET /api/counterfactual: the other configuration's map (side-by-side view).
export interface Counterfactual {
  baseTitle: string;
  title: string;
  note: string;
  captions: string[];
  anatomy: PipelineAnatomy;
  litWith: Record<string, string[]>;
  ghostKind: string;
}

// --- the lab inputs (future_enhancements/27) --------------------------------

// What a reader sets in a lab: the model configuration and the arrivals.
// Mirrors backend/app/models.py `Scenario`; the bounds are enforced there.
export interface Scenario {
  maxBatchSize: number;
  maxQueueDelayUs: number;
  maxQueueSize: number; // 0 = no limit
  loneRequests: number;
  streamRequests: number;
  streamSpacingUs: number;
  burstRequests: number;
}

// The configured run's totals, read off the scheduler's request records.
export interface RunSummary {
  arrived: number;
  served: number;
  rejected: number;
  executions: number;
  gpuBusyUs: number;
  loneLatencyUs: number;
  streamMaxLatencyUs: number;
  burstMaxLatencyUs: number;
  maxLatencyUs: number;
  maxBatcherHoldUs: number;
  heldPastDelay: number;
  streamArrivalPerS: number;
  streamThroughputPerS: number;
  endUs: number;
}

// POST /api/batch: the default trace's shape, plus the inputs and totals.
export interface RunResponse extends BatchResponse {
  inputs: Scenario;
  summary: RunSummary;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  explanation: string;
}

// --- GET /api/frontier (backend/app/frontier.py): the batch-delay sweep -----

export interface FrontierPoint {
  ratePerS: number;
  delayUs: number;
  requests: number;
  executions: number;
  gpuUs: number;
  gpuUsPerRequest: number;
  meanBatch: number;
  p50Us: number;
  p99Us: number;
  throughputPerS: number;
}

// The backend's recommend() as a lookup table: for one rate, a p99 target of
// at least fromP99Us selects this row until the next row of that rate does.
export interface FrontierPick {
  ratePerS: number;
  fromP99Us: number;
  delayUs: number;
  gpuUsPerRequest: number;
  p99Us: number;
  gpuSavingPct: number;
  p99CostUs: number;
}

export interface FrontierArrivalModel {
  id: string;
  name: string;
  description: string;
  seed: number | null;
  points: FrontierPoint[];
  picks: FrontierPick[];
}

export interface FrontierResponse {
  title: string;
  intro: string;
  explain: Explain;
  costNote: string;
  limits: string[];
  instanceCount: number;
  maxBatch: number;
  execBaseUs: number;
  execPerItemUs: number;
  rates: number[];
  delays: number[];
  requestsPerRun: number;
  warmup: number;
  defaultRatePerS: number;
  defaultP99TargetMs: number;
  models: FrontierArrivalModel[];
}

// GET /api/generate (backend/app/generate.py, DCI-119).
export interface GenerateRun {
  batchingStrategy: string;
  tritonMaxBatchSize: number;
  load: number;
  requests: number;
  tokens: number;
  tokensServed: number;
  requestsDropped: number;
  occupancy: number;
  tokensPerS: number;
  meanS: number;
  p99S: number;
  meanShortS: number;
  meanLongS: number;
  meanTtftS: number;
}

export interface KvRun {
  batchSchedulerPolicy: string;
  maxTokensInPagedKvCache: number;
  run: GenerateRun;
  meanCacheTokens: number;
  peakCacheTokens: number;
  meanLiveSequences: number;
  pauses: number;
  recomputedTokens: number;
}

export interface SlotSegment {
  start: number;
  steps: number;
  request: number;
}

export interface SlotStrip {
  batchingStrategy: string;
  tritonMaxBatchSize: number;
  steps: number;
  rows: SlotSegment[][];
  emptyCells: number;
}

export interface GenerateResponse {
  note: string;
  config: {
    weightBytes: number;
    kvBytesPerToken: number;
    hbmBytesPerS: number;
    promptTokens: number;
    replyMin: number;
    replyMax: number;
    maxTokens: number;
    shortReply: number;
    stepMs8: number;
    stepMs32: number;
    expectedOccupancy8: number;
    expectedOccupancy32: number;
    saturatedRequests: number;
    openLoopRequests: number;
    kvTokens: number;
    kvBatch: number;
    kvLoad: number;
  };
  saturated: GenerateRun[];
  openLoop: GenerateRun[];
  kv: KvRun[];
  strips: SlotStrip[];
}

// GET /api/prefill (backend/app/prefill.py, DCI-303). Every figure is an
// estimate from the roofline model.
export interface PrefillRow {
  promptTokens: number;
  needTokensPerStep: number;
  freeTokensPerStep: number;
  memoryMs: number;
  chunkedStepMs: number;
  additiveStepMs: number;
  computeBound: boolean;
  chunkedRequestsPerS: number;
  wholeStepMs: number;
  splitStepMs: number;
  splitPrefillMs: number;
  prefillGpusPerDecodeGpu: number;
  splitRequestsPerSPerGpu: number;
  kvBytes: number;
  kvLinkMs: number;
  kvNvlinkMs: number;
}

export interface PrefillSensitivity {
  mfu: number;
  freeTokensAt512: number;
  hiddenLimitTokens: number;
  chunkedStepMsAt4096: number;
  chunkedRequestsPerSAt4096: number;
  splitRequestsPerSPerGpuAt4096: number;
}

export interface PrefillRun {
  mode: string;
  promptTokens: number;
  load: number;
  requests: number;
  decodeGpus: number;
  prefillGpus: number;
  chunkTokens: number;
  chunkBudget: number | null;
  meanLiveSequences: number;
  requestsPerSPerGpu: number;
  closedRequestsPerSPerGpu: number;
  tpotMs: number;
  p99GapMs: number;
  closedTpotMs: number | null;
  meanTtftMs: number | null;
  p99TtftMs: number | null;
  closedMeanTtftMs: number | null;
  requestsUnfinished: number;
}

export interface PrefillResponse {
  note: string;
  finding: string;
  config: {
    params: number;
    flopPerParam: number;
    listedFlops: number;
    denseFlops: number;
    mfu: number;
    layers: number;
    dModel: number;
    batch: number;
    meanReply: number;
    kvBytesPerToken: number;
    hbmBytesPerS: number;
    kvLinkBytesPerS: number;
    nvlinkBytesPerS: number;
    hiddenLimitTokens: number;
    hiddenLimitFrozenTokens: number;
    simRequests: number;
    simLoad: number;
  };
  rows: PrefillRow[];
  sensitivity: PrefillSensitivity[];
  runs: PrefillRun[];
  resume: {
    batchSchedulerPolicy: string;
    pauses: number;
    recomputedTokens: number;
    meanContextTokens: number;
    resumeMs: number;
    totalS: number;
    shareOfRun: number;
  };
}

// Inputs of different shapes (backend/app/shapes.py).
export interface ShapeRow {
  id: string;
  name: string;
  description: string;
  paddedLength: number | null;
  paddingFactor: number;
  requestsServed: number;
  requestsDropped: number;
  executions: number;
  meanBatch: number;
  gpuUs: number;
  p99Us: number;
  batches: { lengths: number[]; reason: string }[];
}

export interface ShapesResponse {
  title: string;
  intro: string;
  rule: string;
  remedies: { name: string; text: string }[];
  costNote: string;
  shapeLengths: number[];
  rows: ShapeRow[];
}

// The prefill lab and the utilisation control (DCI-303,
// backend/app/prefill_lab.py). Estimates from the roofline.
export type PrefillMode = "whole" | "chunked" | "split";

export interface PrefillAttempt {
  mode: PrefillMode;
  promptTokens: number;
  batch: number;
  chunkTokens: number | null;
  decodeGpus: number;
  prefillGpus: number;
  mfu: number;
}

export interface PrefillOutcome {
  attempt: PrefillAttempt;
  gpus: number;
  memoryMs: number;
  needTokensPerStep: number;
  freeTokensPerStep: number;
  budgetTokensPerStep: number;
  promptTokensPerStep: number;
  hiddenLimitTokens: number;
  computeBound: boolean;
  meanGapMs: number;
  slowestGapMs: number;
  requestsPerS: number;
  requestsPerSPerGpu: number;
  prefillMs: number;
  loneFirstTokenMs: number;
  limitedBy: string;
}
