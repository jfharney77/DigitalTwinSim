// Wire types for the security & resilience simulator.

export type Product = "powerprotect" | "cyberdetect" | "mdr" | "fortzero";
export type ResponseModel = "inhouse" | "mdr";
export type Architecture = "perimeter" | "zerotrust";

// One named part of the estate for the restore order (DCI-090). costPerH is
// the reader's input: a relative weight, not money claimed for any business.
export interface System {
  id: string;
  name: string;
  tb: number;
  costPerH: number;
  needs: string[];
}

export type RestoreOrder = "as-planned" | "largest-first" | "shared";
export type PlanPolicy = "one-block" | RestoreOrder;

export interface ResilienceConfig {
  product: Product;
  estateTb: number;
  changeGbDay: number;
  backupEveryH: number;
  retentionCopies: number;
  dedupeRatio: number;
  vault: boolean;
  vaultSyncEveryH: number;
  restoreGbps: number;
  detection: boolean;
  sensitivity: number;
  response: ResponseModel;
  noiseAlertsDay: number;
  inhouseCapacityDay: number;
  architecture: Architecture;
  assets: number;
  grantsPerUser: number;
  microsegSegments: number;
  reviewCadenceDays: number;
  // Absent = the estate restores as one block. Both keys are left off the
  // wire in that case, so a one-block body is the body it always was.
  systems?: System[];
  restoreOrder?: RestoreOrder;
}

export type EventAction =
  | "incident"
  | "slow-incident"
  | "attempt-restore"
  | "contain"
  | "compromise"
  | "access-review";

export interface SimEvent {
  atH: number;
  action: EventAction;
  value?: number | null;
}

export interface Scenario {
  config: ResilienceConfig;
  durationH: number;
  events: SimEvent[];
}

export type RuleLevel = "ok" | "warning" | "error";

export interface Validation {
  ruleId: string;
  level: RuleLevel;
  message: string;
  source: string;
}

// One retained copy as the map draws it (DCI-056).
export interface CopyMark {
  ageH: number; // hours since the copy was taken, >= 0
  intact: boolean;
}

export interface SimState {
  tH: number;
  cleanTb: number;
  corruptedTb: number;
  incidentActive: boolean;
  contained: boolean;
  backupStorageTb: number;
  repoCopiesIntact: number;
  vaultCopiesIntact: number;
  lastCleanPointAgeH: number;
  repoShelf: CopyMark[]; // oldest first, never longer than retentionCopies
  vaultShelf: CopyMark[];
  nextSyncInH: number; // 0 in the sync hour; -1 when there is no vault
  retentionCopies: number; // slots per shelf
  syncSuspended: boolean; // a detector has fired; the gap stays shut
  vaultCopied: boolean; // a copy crossed the gap on this tick
  corruptionScore: number;
  detected: boolean;
  detectionLatencyH: number;
  falseAlarmsCum: number;
  investigationHoursCum: number;
  alertsBacklog: number;
  timeToContainH: number;
  blastRadiusGb: number;
  restoring: boolean;
  restoreProgressPct: number;
  rtoHours: number;
  decisionHours: number;
  transferHours: number;
  restoreStage: "" | "deciding" | "moving";
  restoreFailed: boolean;
  rpoRealisedH: number; // -1 until a restore is ordered
  outageHours: number;
  peakBlastGb: number;
  recovered: boolean;
  failedRestores: number;
  reachableAssets: number;
  policyChecksPerSession: number;
  staleGrants: number;
  regionLoad: Record<string, number>;
  recoveredWeightPct?: number; // only when the config splits the estate
}

export interface LogEntry {
  tH: number;
  severity: "info" | "warning" | "critical";
  message: string;
}

export interface Summary {
  rpoHours: number;
  rtoHours: number;
  blastRadiusGb: number;
  detectionLatencyH: number;
  timeToContainH: number;
  falseAlarms: number;
  dataRecoveredTb: number;
  recoverySucceeded: boolean;
  failedRestores: number;
  peakReachableAssets: number;
}

// Hours are counted from the restore order, decision hours included.
export interface SystemTiming extends System {
  pipeHours: number;
  startH: number;
  backAtH: number;
}

export interface PolicyOutcome {
  policy: PlanPolicy;
  weightedDowntime: number; // sum(costPerH x backAtH), unit-hours
  backAtH: Record<string, number>;
}

export interface RestorePlan {
  policy: RestoreOrder;
  orderedAtH: number; // -1 = no restore was ordered
  moveStartsAfterH: number;
  failedFirstAttempt: boolean;
  totalCostPerH: number;
  weightedDowntime: number;
  lastBackAtH: number;
  systems: SystemTiming[]; // in the order they come back
  policies: PolicyOutcome[];
  bruteForceChecked: boolean;
  bestWeightedDowntime: number | null;
  bestOrder: string[];
  greedyIsOptimal: boolean | null;
  weightsNote: string;
}

export interface SimResponse {
  validations: Validation[];
  trace: SimState[];
  log: LogEntry[];
  summary: Summary;
  restorePlan?: RestorePlan; // only when the config splits the estate
}

export type RegionKind =
  | "estate" | "backup" | "gap" | "vault" | "analytics" | "queue"
  | "responder" | "identity" | "segment" | "policy";

export interface MapRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
}

export interface ResilienceMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: MapRegion[];
  overview: string;
  sources: { label: string; url: string }[];
}

export interface ConfigPreset {
  id: string;
  name: string;
  blurb: string;
  config: ResilienceConfig;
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
