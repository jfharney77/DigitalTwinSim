// Wire types for the ME5 RAID physics simulator. These mirror the
// pydantic models in backend/app/models.py (snake_case → camelCase).

export type ArrayModel = "ME5012" | "ME5024";
export type DriveType = "hdd-7.2k" | "hdd-10k" | "ssd";
export type RaidLevel = "1" | "5" | "6" | "10" | "adapt";
export type HostInterface = "iSCSI" | "SAS" | "FC";

export const MODEL_MAX_DRIVES: Record<ArrayModel, number> = {
  ME5012: 12,
  ME5024: 24,
};
export const DRIVE_TB_OPTIONS = [2, 4, 8, 12, 16, 20];
export const WRITE_PENALTY: Record<RaidLevel, number> = {
  "1": 2,
  "10": 2,
  "5": 4,
  "6": 6,
  adapt: 6,
};

// Display names for the RAID levels ("adapt" is Dell's distributed RAID).
export function raidName(level: RaidLevel, width = 8): string {
  return level === "adapt" ? `ADAPT ${width}+2` : `RAID ${level}`;
}

export interface ArrayConfig {
  model: ArrayModel;
  driveType: DriveType;
  driveCount: number;
  driveTb: number;
  raidLevel: RaidLevel;
  spares: number;
  controllers: number;
  hostInterface: HostInterface;
  // DCI-089 ADAPT and quick rebuild; DCI-094 SSD read cache. Optional so a
  // saved #run= link from before these existed still reads.
  adaptWidth?: 8 | 16;
  allocatedPct?: number;
  readCacheTb?: number;
  readCacheSsds?: number;
  readCacheGroups?: number;
  readSkewAlpha?: number;
  hotVolumeTb?: number;
  // DCI-278: commands each 7.2k drive may hold. Left out (undefined) is the
  // twin's pinned 80 IOPS and 10 ms, and sends the same body as before.
  queueDepth?: number;
}

export interface Workload {
  offeredKiops: number;
  readPct: number;
  blockKb: number;
}

export type EventAction =
  | "set-workload"
  | "fail-drive"
  | "replace-drive"
  | "fail-controller"
  | "restore-controller"
  | "set-offered";

export interface SimEvent {
  atMin: number;
  action: EventAction;
  index?: number | null;
  value?: number | null;
  workload?: Workload | null;
}

export interface Scenario {
  config: ArrayConfig;
  workload: Workload;
  durationMin: number;
  tickMinutes: number;
  events: SimEvent[];
}

export type RuleLevel = "ok" | "warning" | "error";

export interface Validation {
  ruleId: string;
  level: RuleLevel;
  message: string;
  source: string;
}

export interface SimState {
  t: number;
  online: boolean;
  offeredKiops: number;
  servedReadKiops: number;
  servedWriteKiops: number;
  servedKiops: number;
  throughputMbps: number;
  latencyMs: number;
  backendDiskKiops: number;
  readCost: number;
  writePenalty: number;
  diskUtilPct: number;
  saturated: boolean;
  controllersAlive: number;
  drivesServing: number;
  drivesFailed: number;
  sparesLeft: number;
  degraded: boolean;
  rebuilding: boolean;
  rebuildPct: number;
  rebuildHoursRemaining: number;
  riskIndex: number;
  rawTb: number;
  usableTb: number;
  overheadTb: number;
  spareTb: number;
  regionStates: Record<string, string>;
  // The running rebuild as region ids; null / empty when none runs.
  rebuildTarget: string | null;
  rebuildReplaces: string | null;
  rebuildReads: string[];
  // ADAPT: no target drive; the data goes into spare space on every survivor.
  rebuildDistributed?: boolean;
  spareSpaceDrives?: number | null;
  // SSD read cache (all zero with none).
  cacheHitRatio?: number;
  cacheWarmPct?: number;
  cachePromoteMbps?: number;
  cacheReadKiops?: number;
  readLatencyMs?: number | null;
  // The write cache (TI-141); null while the array is offline.
  writeLatencyMs?: number | null;
  writeCacheMode?: "write-back" | "write-through" | null;
  cacheDirtyPct?: number;
}

export interface LogEntry {
  t: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface DurabilityOption {
  raidLevel: RaidLevel;
  usableTb: number;
  mttdlYears: number;
  mttdlYearsNoUre: number;
  pLoss5y: number;
}

// The durability model's read-out for the build (backend durability.py).
export interface Durability {
  raidLevel: RaidLevel;
  members: number;
  afrPct: number;
  bitsPerError: number;
  repairHours: number;
  waitsForDrive: boolean;
  drivesRead: number;
  pUrePerRebuild: number;
  mttdlYears: number;
  mttdlYearsNoUre: number;
  mttdlYearsCorrelated: number;
  correlatedFactor: number;
  pLoss1y: number;
  pLoss5y: number;
  pLoss1yNoUre: number;
  pLoss5yNoUre: number;
  ureShare: number;
  dominant: "ure" | "failure";
  dominantText: string;
  alternatives: DurabilityOption[];
}

export interface Summary {
  peakServedKiops: number;
  peakLatencyMs: number;
  steadyServedKiops: number;
  rebuildHoursTotal: number;
  dataLost: boolean;
  offlineReason: string;
  usableTb: number;
  durability: Durability | null;
  adapt?: AdaptSummary | null;
  readCache?: ReadCacheSummary | null;
}

export interface AdaptSummary {
  width: number;
  survivors: number;
  perDriveMbps: number;
  rateMbps: number;
  allocatedPct: number;
  windowHours: number;
  traditionalHours: number;
  speedup: number;
}

export interface ReadCacheSummary {
  cacheTb: number;
  alpha: number;
  hotVolumeTb: number;
  pages: number;
  hotPages: number;
  hitRatio: number;
  fillHours: number;
  pageMib: number;
  promoteMbps: number;
  curve: { cacheTb: number; hitRatio: number }[];
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
}

export type RegionKind = "drive" | "controller" | "power" | "cache";

export interface ArrayRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface ArrayMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ArrayRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface ConfigPreset {
  id: string;
  name: string;
  blurb: string;
  config: ArrayConfig;
}

export interface WorkloadPreset {
  id: string;
  name: string;
  workload: Workload;
}

export interface GuidedScenario {
  id: string;
  title: string;
  narration: string[];
  question: string;
  scenario: Scenario;
}

export interface Explain {
  id: string;
  title: string;
  equation: string;
  inputs: string[];
  explanation: string;
}

export interface ConstantInfo {
  value: number;
  unit: string;
  source: string;
  estimated: boolean;
  blurb: string;
}

export interface ConstantsResponse {
  constants: Record<string, ConstantInfo>;
  riskFactors: Record<string, number>;
  riskFactorSource: string;
}
