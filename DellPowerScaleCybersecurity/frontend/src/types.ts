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
