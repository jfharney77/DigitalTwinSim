import type { Viz } from "@twinsim/twin-ui";
// Wire types for the NVIDIA Run:ai visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "controlplane"
  | "scheduler"
  | "department"
  | "project"
  | "queue"
  | "pool"
  | "node"
  | "storage";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface PoolRegion {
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

export interface PoolAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PoolRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type SchedulePhase =
  | "quotas"
  | "inquota"
  | "borrow"
  | "return"
  | "reclaim"
  | "resume"
  | "steady"
  // the non-preemptible-over-quota failure scenario
  | "waits"
  | "unhurt"
  | "admitted"
  // a reader's lab run: phases name the time of day
  | "open"
  | "morning"
  | "midday"
  | "request"
  | "settled"
  | "evening"
  | "close";

export type ProjectId = "vision" | "nlp" | "robotics";
export type JobStatus = "unsubmitted" | "pending" | "running" | "terminating" | "done";
export type GpuStatus = "idle" | "running" | "terminating";
export type PolicyId = "reclaim" | "static" | "noreclaim";

export interface GpuSlot {
  index: number;
  nodeRegion: string;
  status: GpuStatus;
  jobId: string | null;
  project: ProjectId | null;
  overQuota: boolean;
}

export interface JobState {
  id: string;
  name: string;
  project: ProjectId;
  category: "build" | "train" | "deploy";
  gpus: number;
  priority: number;
  preemptible: boolean;
  status: JobStatus;
  progressMinutes: number;
  checkpointedMinutes: number;
  checkpointIntervalMinutes: number | null;
  lostGpuMinutes: number;
  evictions: number;
  waitedMinutes: number;
  entitled: boolean;
  // GET /api/checkpointing only (CheckpointJobState): why the workload
  // checkpoints when it does, and what its writes have cost.
  quotaState?: QuotaState | null;
  interruptMeanMinutes?: number | null;
  periodicWrites?: boolean;
  wasteRate?: number | null;
  checkpointWrites?: number;
  checkpointingGpuMinutes?: number;
}

export type QuotaState = "borrowing" | "inquota";

export interface ProjectState {
  id: ProjectId;
  name: string;
  region: string;
  queueRegion: string;
  quota: number;
  allocated: number;
  withinQuota: number;
  overQuota: number;
  unusedQuota: number;
  pendingJobs: number;
}

export interface PolicyCounters {
  policy: PolicyId;
  gpusAllocated: number;
  gpusIdle: number;
  jobsPending: number;
  gpusIdleWhileJobsWait: number;
  guaranteesViolated: number;
  ownerWaitMinutes: number;
  evictions: number;
  lostGpuMinutes: number;
  usefulGpuMinutes: number;
  idleGpuMinutes: number;
  // GET /api/checkpointing only.
  checkpointingGpuMinutes?: number;
}

export interface ScheduleState {
  step: number;
  phase: SchedulePhase;
  label: string;
  description: string;
  activeRegions: string[];
  clock: string;
  gpus: GpuSlot[];
  jobs: JobState[];
  projects: ProjectState[];
  poolGpus: number;
  gpusAllocated: number;
  gpusIdle: number;
  gpusBorrowed: number;
  jobsPending: number;
  gpusTerminating: number;
  gpusIdleWhileJobsWait: number;
  guaranteesViolated: number;
  ownerWaitMinutes: number;
  evictions: number;
  lostGpuMinutes: number;
  allocatedGpuMinutes: number;
  idleGpuMinutes: number;
  usefulGpuMinutes: number;
  terminatingGpuMinutes: number;
  counterfactuals: PolicyCounters[];
  elapsedMinutes: number;
  cycleCost: number;
  // A lab run only: the policy this trace follows. Absent on the fixed
  // traces, which follow Run:ai's.
  policy?: PolicyId;
  // GET /api/checkpointing only: GPU-minutes spent writing checkpoints, the
  // fourth term of the ledger. Absent where a write is free.
  checkpointingGpuMinutes?: number;
}

// The interval model served beside the checkpointing trace
// (backend/app/models.py, CheckpointModel). Every input is an estimate and
// carries its own basis.
export interface CheckpointEstimate {
  id: string;
  symbol: string;
  name: string;
  value: number;
  unit: string;
  basis: string;
}

export interface IntervalRow {
  quotaState: QuotaState;
  gpus: number;
  interruptMeanMinutes: number;
  approximation: "young" | "daly";
  optimalIntervalMinutes: number;
  wasteAtHabits: number[];
  wasteAtOptimum: number;
}

export interface CheckpointModel {
  policy: "young";
  writeMinutes: number;
  borrowMeanMinutes: number;
  gpuMtbfHours: number;
  reclaimsObserved: number;
  borrowedMinutesBeforeReclaim: number;
  estimates: CheckpointEstimate[];
  habitMinutes: number[];
  rows: IntervalRow[];
  borrowerIntervalMinutes: number;
  expectedLossMinutes: number;
  fixedIntervalMinutes: number;
  fixedExpectedLossMinutes: number;
  lostGpuMinutes: number;
  checkpointingGpuMinutes: number;
  fixedLostGpuMinutes: number;
  caveats: string[];
}

export interface PolicyInfo {
  id: PolicyId;
  name: string;
  summary: string;
}

export interface PoolInfo {
  name: string;
  poolGpus: number;
  nodes: number;
  gpusPerNode: number;
  projects: { id: ProjectId; name: string; quota: number }[];
  jobs: {
    id: string;
    name: string;
    project: ProjectId;
    category: string;
    gpus: number;
    priority: number;
    preemptible: boolean;
    submitClock: string;
    workMinutes: number | null;
    checkpointIntervalMinutes: number | null;
  }[];
  policies: PolicyInfo[];
}

export interface ScheduleResponse {
  trace: ScheduleState[];
  viz?: Viz | null;
  pool: PoolInfo;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
}

export interface CheckpointResponse extends ScheduleResponse {
  checkpointing: CheckpointModel;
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

// --- the lab inputs (future_enhancements/27) --------------------------------

// What a reader sets in a lab. Mirrors backend/app/models.py `Scenario`; the
// bounds are enforced there. Robotics' quota is what the other two leave.
export interface Scenario {
  policy: PolicyId;
  visionQuota: number;
  nlpQuota: number;
  sweepCheckpointMinutes: number;
  workloads: string[];
}

// The run's end-of-day totals, read off the trace's own tables.
export interface RunSummary {
  policy: PolicyId;
  visionQuota: number;
  nlpQuota: number;
  roboticsQuota: number;
  workloadsSubmitted: number;
  usefulGpuMinutes: number;
  lostGpuMinutes: number;
  idleGpuMinutes: number;
  evictions: number;
  ownerWaitMinutes: number;
  peakIdleWhileJobsWait: number;
  peakGuaranteesViolated: number;
  visionWaitMinutes: number;
  nlpWaitMinutes: number;
  roboticsWaitMinutes: number;
  elapsedMinutes: number;
}

// POST /api/schedule: the default trace's shape, plus the inputs and totals.
export interface RunResponse extends ScheduleResponse {
  inputs: Scenario;
  summary: RunSummary;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  explanation: string;
}

// Node topology (DCI-103): GET /api/topology. The states extend the trace's
// own; every field below is computed by the backend from its tables.
export type Placement = "flat" | "node";

export interface ConsolidationDecision {
  gang: string;
  node: number;
  movers: string[];
  costGpuMinutes: number;
  benefitGpuMinutes: number;
  moved: boolean;
}

export interface TopologyJobState extends JobState {
  nodes: number[];
  straddles: boolean;
  commFraction: number | null;
  stepSlowdown: number | null;
  moves: number;
  consolidationLostGpuMinutes: number;
}

export interface TopologyState extends ScheduleState {
  placement: Placement;
  gangsStraddling: number;
  gpusStrandedForGangs: number;
  consolidationLostGpuMinutes: number;
  straddleCostGpuMinutes: number;
  consolidations: ConsolidationDecision[];
  placementNote: string;
}

export interface GangCrossover {
  jobId: string;
  gpus: number;
  workMinutes: number;
  commFraction: number;
  sigmaHierarchical: number;
  sigmaFlatRing: number;
  waitWorthHierarchicalMinutes: number;
  waitWorthFlatRingMinutes: number;
}

export interface FragmentationRow {
  load: number;
  placement: string;
  waitGangMinutes: number;
  waitSmallerMinutes: number;
  strandedShare: number;
  straddlingShare: number;
}

export interface TopologyModel {
  scenario: string;
  placement: Placement;
  consolidate: boolean;
  nvlinkGbPerS: number;
  scaleOutGbPerS: number;
  linkRatio: number;
  ratioFlatRingTwoServers: number;
  ratioHierarchicalTwoServers: number;
  restartMinutes: number;
  gangs: GangCrossover[];
  estimates: CheckpointEstimate[];
  fragmentation: FragmentationRow[];
  consolidation: {
    label: string;
    waitGangMinutes: number;
    waitSmallerMinutes: number;
    lostShareOfBusy: number;
    movesPerDay: number;
  }[];
  simulatedHours: number;
  ctmcExact: number;
  ctmcSimulated: number;
  caveats: string[];
}

export interface TopologyResponse extends ScheduleResponse {
  trace: TopologyState[];
  topology: TopologyModel;
}

// A power budget for the pool (DCI-128): GET /api/power.
export interface PowerWorkload {
  id: string;
  gpus: number;
  quotaStatus: "in" | "over";
  pinned: boolean;
  memBound: number;
  duty: number;
  phi: number;
  capWPerGpu: number;
  rate: number;
  marginalPerKw: number;
}

export interface PowerPolicyResult {
  policy: string;
  name: string;
  throughputFraction: number;
  powerW: number;
  feasible: boolean;
  capW: number | null;
}

export interface PowerStep {
  step: number;
  clock: string;
  gpusIdle: number;
  fullW: number;
  budgetW: number;
  poolW: number;
  feasible: boolean;
  lambdaPerKw: number | null;
  throughputFraction: number;
  workloads: PowerWorkload[];
  wattsWastedAtBarriers: number;
  policies: PowerPolicyResult[];
  evictId: string | null;
  evictIdleFraction: number | null;
  evictPoweredDownFraction: number | null;
}

export interface PowerModel {
  budgetPct: number;
  policy: string;
  estimates: CheckpointEstimate[];
  caveats: string[];
}

export interface PowerResponse {
  steps: PowerStep[];
  power: PowerModel;
}

// An owner that keeps coming back (TI-054): GET/POST /api/thrash.
export interface ThrashInput {
  period: number;
  ownerMinutes: number;
  checkpoint: number;
  restart: number;
  minRuntime: number;
  grace: number;
}

export type ThrashKind = "restart" | "saved" | "lost" | "open" | "write" | "owner";

export interface ThrashSegment {
  kind: ThrashKind;
  start: number;
  end: number;
  window: number;
  startClock: string;
  gpusAllocated: number;
}

export interface ThrashSweepPoint {
  minRuntime: number;
  savedMinutesPerWindow: number;
  savedGpuMinutes: number;
  savedShare: number;
  ownerWaitMinutes: number;
}

export interface ThrashResponse {
  inputs: ThrashInput;
  borrowerName: string;
  borrowerGpus: number;
  dayMinutes: number;
  writeMinutes: number;
  ownerWindowMinutes: number;
  heldMinutes: number;
  firstSaveMinutes: number;
  savedMinutesPerWindow: number;
  cycleMinutes: number;
  ownerJobs: number;
  ownerWaitMinutesPerJob: number;
  ownerWaitMinutesTotal: number;
  borrowerGpuMinutes: number;
  ownerGpuMinutes: number;
  savedGpuMinutes: number;
  busyGpuMinutesThatSavedNothing: number;
  restartGpuMinutes: number;
  lostGpuMinutes: number;
  writingGpuMinutes: number;
  openGpuMinutes: number;
  savedShare: number;
  exitSaves: boolean;
  intro: string;
  verdict: string;
  minRuntimeCaption: string;
  graceCaption: string;
  guarantee: string;
  segments: ThrashSegment[];
  sweep: ThrashSweepPoint[];
}
