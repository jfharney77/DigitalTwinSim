// Wire types for the Data Domain dedupe simulator. These mirror the
// pydantic models in backend/app/models.py (snake_case → camelCase).

export type ApplianceId = "dd3410" | "dd6410" | "dd9910" | "dd-all-flash";

// One hardware configuration of an appliance sold as a licence on installed
// disks (DCI-052). activeTbu is the most a licence can unlock on it.
export interface CapacityTier {
  label: string;
  rawTb: number;
  activeTbu: number;
  dataDrives: number;
}

export interface Appliance {
  id: ApplianceId;
  name: string;
  usableTb: number;
  indexRamGb: number;
  dataDrives: number;
  driveKind: "hdd" | "ssd";
  boostMaxTbPerHr: number;
  blurb: string;
  source: string;
  estimated: boolean;
  licenceStepTbu?: number | null;
  minLicenceTbu?: number | null;
  tiers?: CapacityTier[] | null;
  defaultTier?: number | null;
}

export interface Dataset {
  fullTb: number;
  dailyChangePct: number;
  entropyPct: number;
}

export interface Schedule {
  retentionDays: number;
}

export type EventAction =
  | "set-change-rate"
  | "set-entropy"
  | "enable-host-encryption"
  | "disable-host-encryption"
  | "ransomware-start"
  | "ransomware-stop"
  | "add-licence"
  | "add-shelf";

export interface SimEvent {
  atDay: number;
  action: EventAction;
  value?: number | null;
}

export interface Scenario {
  appliance: ApplianceId;
  dataset: Dataset;
  schedule: Schedule;
  durationDays: number;
  events: SimEvent[];
  // Licensed capacity (DCI-052): read only on an appliance with tiers.
  licensedTbu?: number | null;
  installedTier?: number | null;
}

export type RuleLevel = "ok" | "warning" | "error";

export interface Validation {
  ruleId: string;
  level: RuleLevel;
  message: string;
  source: string;
}

export interface SimState {
  day: number;
  generationsRetained: number;
  logicalTb: number;
  physicalTb: number;
  dedupeRatio: number;
  todaysLogicalTb: number;
  todaysNovelPhysicalTb: number;
  gcReclaimedTb: number;
  // Today's stream stage by stage (DCI-051).
  todaysUniqueLogicalTb: number;
  todaysStrandedTb: number;
  capacityUsedPct: number;
  licensedTbu: number | null;
  installedCeilingTbu: number | null;
  ceilingUsedPct: number | null;
  capacityTrendTb: number;
  capacityNoticed: boolean;
  streamEntropyPct: number;
  entropyAlarm: boolean;
  hostEncrypted: boolean;
  ransomwareActive: boolean;
  encryptedFractionPct: number;
  uniqueChunksM: number;
  indexGb: number;
  // The fingerprint index (DCI-053).
  chainDepth: number;
  lpcMissRate: number;
  filterBitsPerChunk: number;
  filterFpr: number;
  ioPerChunk: number;
  diskCeilingGbps: number | null;
  writeCeilingGbps: number | null;
  cpuCeilingGbps: number;
  ingestLimit: "idle" | "disk" | "write" | "cpu";
  ingestGbps: number;
  logicalIngestGbps: number;
  backupWindowHours: number;
  // Restoring all of tonight's backup (TI-091): modelled figures.
  restoreGbps: number;
  restoreHours: number;
  restoreDiskGbps: number | null;
  restoreMbPerRead: number;
  regionLoad: Record<string, number>;
}

export interface LogEntry {
  day: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  finalRatio: number;
  finalLogicalTb: number;
  finalPhysicalTb: number;
  peakStreamEntropyPct: number;
  alarmDay: number;
  capacityFullDay: number;
  capacityNoticeDay: number;
  finalCapacityUsedPct: number;
  peakBackupWindowHours: number;
  worstRestoreHours: number;
  summaryVectorGb: number;
  lpcContainers: number;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
}

export type RegionKind =
  | "source" | "transport" | "chunk" | "index" | "store" | "clean";

export interface PipelineRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface PipelineMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: PipelineRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface DatasetPreset {
  id: string;
  name: string;
  blurb: string;
  appliance: ApplianceId;
  dataset: Dataset;
  schedule: Schedule;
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

// --- The cleaner's schedule and Retention Lock (DCI-294) --------------------
// Served by GET /api/cleaning and POST /api/cleaning/simulate; /api/simulate
// knows none of it.

export interface CleanPolicy {
  cleanEveryDays: number;
  cleanWeekday: number;
  lockDays: number;
  deleteRetry: "never" | "daily";
  retryFromDay: number | null;
}

export interface CleanScenario extends Scenario {
  cleaning?: CleanPolicy;
}

export interface CleanDay {
  day: number;
  liveTb: number;
  reclaimableTb: number;
  heldByLockTb: number;
  orphanedByLockTb: number;
  reclaimedTb: number;
  cleanRan: boolean;
  nextCleanInDays: number;
  catalogGenerations: number;
  applianceGenerations: number;
  deletesRefused: number;
  heldGenerations: number;
  orphanedGenerations: number;
  spaceAlert: boolean;
  dailyCleanTb: number;
}

export interface CleanSummary {
  steadyTb: number;
  expiredPerDayTb: number;
  peakPhysicalTb: number;
  peakDay: number;
  spaceAlertPct: number;
  spaceAlertDay: number;
  finalOrphanedGenerations: number;
  finalHeldGenerations: number;
  closedFormSawtoothPeakTb: number;
  closedFormLockOverhangTb: number;
  closedFormDaysToAlert: number | null;
  closedFormAlertDay: number | null;
}

export interface CleanResponse extends SimResponse {
  ledger: CleanDay[];
  cleaning: CleanSummary;
}

export interface CleanGuided {
  id: string;
  title: string;
  narration: string[];
  question: string;
  scenario: CleanScenario & { cleaning: CleanPolicy };
}

export interface CleaningGuide {
  scenarios: CleanGuided[];
  defaultPolicy: CleanPolicy;
  weeklyPolicy: CleanPolicy;
  spaceAlertPct: number;
  sources: { label: string; url: string; howRead: string }[];
  assumptions: string[];
}
