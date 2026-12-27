import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerScale Cybersecurity Suite visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "user"
  | "share"
  | "namespace"
  | "audit"
  | "detector"
  | "snapshot"
  | "siem"
  | "dr"
  | "gap"
  | "vault";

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

export type IncidentPhase =
  | "steady"
  | "intrusion"
  | "encrypt"
  | "signal"
  | "snapshot"
  | "lockout"
  | "vaulthold"
  | "triage"
  | "restore"
  | "reinstate"
  | "vaultsync"
  | "resumed";

export type Severity = "none" | "warning" | "major" | "critical";

export interface IncidentState {
  step: number;
  phase: IncidentPhase;
  label: string;
  description: string;
  activeRegions: string[];
  deniedUsers: string[];
  usersTotal: number;
  usersWithAccess: number;
  unaffectedUsersInterrupted: number;
  clusterServing: boolean;
  severity: Severity;
  eventOpen: boolean;
  filesEncrypted: number;
  protectiveSnapshots: number;
  filesRestoredFromEventSnapshot: number;
  filesRestoredFromScheduledSnapshot: number;
  filesAwaitingRestore: number;
  vaultReplicationHeld: boolean;
  vaultLinkOpen: boolean;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface IncidentResponse {
  trace: IncidentState[];
  viz?: Viz | null;
  // Which identity reaches which shares (backend/app/engine.py ACCESS).
  access: Record<string, string[]>;
  compromisedUser: string;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // The fast incident's clock (DCI-226); null on the slow variant.
  timing: Timing | null;
  // The slow attack's thresholds (DCI-228); null on the fast incident.
  slow: SlowReport | null;
}

export interface Timing {
  t: Record<string, number>;
  firstEncrypted: number;
  encryptFilesPerSecond: number;
  scheduledSnapshotAgeHours: number;
}

export type DetectorId = "rate" | "by-period" | "daily-total";

export interface OwnerProfile {
  singlesPerHDay: number;
  burstsPerHDay: number;
  burstMean: number;
  singlesPerHNight: number;
  dayHours: number;
}

export interface WindowRow {
  windowS: number;
  threshold: number;
  oneWindowThreshold: number;
  nightFiles: number;
  dayFiles: number;
  silentNightFiles: number;
}

export interface DetectorOption {
  id: DetectorId;
  name: string;
  summary: string;
  nightFiles: number;
  dayFiles: number;
  filesPerDay: number;
  daysToReach: number | null;
  falseLockoutsPerYearBudget: number;
}

export interface SlowReport {
  profile: OwnerProfile;
  calibrated: boolean;
  seed: number;
  days: number;
  reachFiles: number;
  windows: WindowRow[];
  nightThreshold: number;
  nightFiles: number;
  dailyThreshold: number;
  dailyExtraFiles: number;
  detectors: DetectorOption[];
  traceImplied: {
    threshold: number;
    windowS: number;
    falseDayShare: number;
    falseLockoutsPerYear: number;
    workingDays: number;
  };
  notes: string[];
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

// The stolen-administrator variant (TI-088, backend/app/admin.py).
export type AdminPhase =
  | "steady"
  | "intrusion"
  | "delete-snapshots"
  | "encrypt"
  | "signal"
  | "lockout"
  | "triage"
  | "restore";

export type MpaSetting = "off" | "on";

export type RestoreSource = "scheduled-snapshot" | "protective-snapshots" | "vault";

export interface AdminState extends Omit<IncidentState, "phase"> {
  phase: AdminPhase;
  restoreSources: RestoreSource[];
  snapshotDelete: "not-tried" | "pending" | "rejected" | "done";
  accountDisabled: boolean;
  filesRestoredFromVault: number;
  recoveryPointAgeHours: number;
}

export interface AdminResponse extends Omit<IncidentResponse, "trace" | "timing" | "slow"> {
  trace: AdminState[];
  scenario: string;
  mpa: MpaSetting;
  vaultAgeHours: number;
  admin: {
    scheduledHoldsAll: number;
    assumptions: string[];
    sources: SourceLink[];
  };
}
