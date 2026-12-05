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
  | "admitted";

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
}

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
