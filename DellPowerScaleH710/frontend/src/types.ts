import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerScale H710 and A310 twin. These mirror the
// pydantic models in backend/app/models.py, which serialize
// snake_case → camelCase.

export type RegionKind =
  | "namespace"
  | "pool"
  | "cpu"
  | "media"
  | "cache"
  | "metrics"
  | "interconnect"
  | "policy";

export type NodeKind = "flash" | "h710" | "a310";
export type Limiter = "disk" | "cpu" | "network";

export interface Pool {
  id: NodeKind;
  kind: NodeKind;
  name: string;
  platform: string;
  nodes: number;
  drivesPerNode: number;
  driveKind: string;
  driveTb: number;
  coresPerNode: number;
  memoryGb: number;
  frontEndPorts: number;
  frontEndGbps: number;
  cpuLabel: string;
  drives: number;
  rawTb: number;
  diskCeilingMbps: number;
  cpuCeilingMbps: number;
  networkCeilingMbps: number;
  readMbps: number;
  readLimiter: Limiter;
}

export interface PolicyRule {
  order: number;
  name: string;
  matches: string;
  target: NodeKind;
}

export interface Constant {
  id: string;
  value: number;
  unit: string;
  source: string;
  estimated: boolean;
  blurb: string;
}

export interface SweepPool {
  poolId: NodeKind;
  readMbps: number;
  readLimiter: Limiter;
}

export interface SweepRow {
  mbpsPerCore: number;
  isDefault: boolean;
  pools: SweepPool[];
}

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ClusterRegion {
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

export interface ClusterAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ClusterRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  pools: Pool[];
}

export type FilePhase =
  | "ingest"
  | "age-flash"
  | "policy-h"
  | "age-hybrid"
  | "policy-a"
  | "recall"
  | "steady";

export interface FileState {
  step: number;
  phase: FilePhase;
  label: string;
  description: string;
  activeRegions: string[];
  elapsedDays: number;
  cycleCost: number;
  filePath: string;
  fileSizeGb: number;
  filePool: NodeKind;
  moved: boolean;
  pathChanges: number;
  cfPathChanges: number;
  movesDone: number;
  daysSinceAccess: number;
  readsPerDay: number;
  diskCeilingMbps: number;
  cpuCeilingMbps: number;
  networkCeilingMbps: number;
  readMbps: number;
  readLimiter: Limiter;
  readSeconds: number;
  flashUsedTb: number;
  h710UsedTb: number;
  a310UsedTb: number;
  usedTb: number;
  clusterRawTb: number;
  // Only on the atime-off scenario's steps.
  recordedDaysSinceAccess?: number;
  trueDaysSinceAccess?: number;
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
  finalPool: NodeKind;
  finalReadMbps: number;
  trackingOnPool: NodeKind;
  trackingOnReadMbps: number;
}

export interface NamespaceResponse {
  trace: FileState[];
  viz?: Viz | null;
  pools: Pool[];
  policy: PolicyRule[];
  constants: Constant[];
  ceilingSweep: SweepRow[];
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

// The policy as a bet (DCI-235): GET /api/policy.
export interface MoveRow {
  day: number;
  readsPerDay: number;
  readsLeft: number;
  waitH710Hours: number;
  waitA310Hours: number;
}

export interface ReadCurve {
  kind: "exponential" | "longtail";
  name: string;
  scaleDays: number;
  dailyUntil: number;
  monthlyUntil: number;
  archiveDay: number | null;
  waitHours: number;
  quietProbability: number;
  moves: MoveRow[];
  points: { day: number; readsPerDay: number }[];
}

export interface PolicyBet {
  youngDays: number;
  coldDays: number;
  horizonDays: number;
  lastReadDay: number;
  readSeconds: Record<string, number>;
  tracePoints: { day: number; readsPerDay: number; fitted: boolean }[];
  curves: ReadCurve[];
}
