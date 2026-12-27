import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Secure Connect Gateway visualizer. These mirror the
// pydantic models in backend/app/models.py, which serialize snake_case →
// camelCase.

export type RegionKind =
  | "admin"
  | "policy"
  | "bmc"
  | "device"
  | "policycache"
  | "audit"
  | "listener"
  | "collector"
  | "comms"
  | "remote"
  | "firewall"
  | "ingest"
  | "casework"
  | "broker"
  | "logistics"
  | "relay"
  | "portal"
  | "agent";

export type Zone = "site" | "gateway" | "boundary" | "dell";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface MapRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Which side of the customer's firewall the region is on; the renderer
  // outlines each zone from this field.
  zone: Zone;
  photo: Photo | null;
}

// One connection on the map. `source` is the region that opens it.
export interface Flow {
  id: string;
  source: string;
  target: string;
  port: number | null;
  protocol: string;
  label: string;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface GatewayMap {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: MapRegion[];
  flows: Flow[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type SupportPhase =
  | "watch"
  | "alert"
  | "forward"
  | "case"
  | "dispatch"
  | "request"
  | "policy"
  | "tunnel"
  | "session"
  | "closed";

export type CaseStatus = "none" | "open" | "closed";
export type PartStatus = "none" | "dispatched" | "installed";
export type SessionStatus = "none" | "requested" | "approved" | "open" | "ended";

export interface SupportState {
  step: number;
  phase: SupportPhase;
  label: string;
  description: string;
  activeRegions: string[];
  activeFlows: string[];
  // The hero counter: zero on every step.
  inboundConnectionsFromDell: number;
  inboundFirewallPortsOpened: number;
  outboundConnectionsOpen: number;
  outboundPortsUsed: number[];
  sessionsRequested: number;
  sessionsApproved: number;
  sessionsOpened: number;
  sessionsWithoutPolicyApproval: number;
  sessionStatus: SessionStatus;
  caseStatus: CaseStatus;
  partStatus: PartStatus;
  alertsForwarded: number;
  telemetrySentMb: number;
  auditRecords: number;
  approvalWaitMinutes: number;
  elapsedMinutes: number;
  cycleCost: number;
}

export interface SupportResponse {
  trace: SupportState[];
  viz?: Viz | null;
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
