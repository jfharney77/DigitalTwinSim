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
export type SessionStatus = "none" | "requested" | "approved" | "open" | "ended" | "denied";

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

// drive-fails-during-gateway-restart: the extra fields on each step.
export interface RestartState extends SupportState {
  alertsSent: number;
  alertsReceived: number;
  alertsLost: number;
  minutesDegradedUnreported: number;
  gatewayRestarting: boolean;
}

export type Transport = "trap" | "redfish";

export interface RestartChoice {
  transport: Transport;
  outage: number;
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  faultStepNote: string;
  heroMetric: string;
  basis: string;
  sources: SourceLink[];
}

// The request the support page plays; null is the trace's usual telling.
export interface ApprovalVariant {
  coverage: string;
  requestAt: string;
  timeout: number | null;
}

export interface Choice {
  id: string;
  name: string;
}

export interface CoverageRow {
  coverage: string;
  label: string;
  arrivals: string;
  meanReplyMin: number;
  coveredHoursPerWeek: number;
  meanMin: number;
  medianMin: number;
  p90Min: number;
  within30: number;
  refusedAt60: number;
  refusedAt1440: number;
}

export interface CoverageResponse {
  rows: CoverageRow[];
  coverages: Choice[];
  requestTimes: Choice[];
  timeouts: number[];
  arrivals: Choice[];
  note: string;
  sources: SourceLink[];
}

export interface StormConfig {
  alerts: number;
  arrivalSpreadMin: number;
  collectionMb: number;
  collectionMin: number;
  concurrency: number;
  uplinkMbps: number;
  dedupeIncident: boolean;
}

export interface StormResult {
  firstCaseMin: number;
  lastCaseMin: number;
  boundBy: "collection" | "upload";
  bytesOutGb: number;
  cases: number;
  timeline: [number, number][];
}

export interface StormRun {
  concurrency: number;
  uplinkMbps: number;
  result: StormResult;
}

export interface StormResponse {
  scenario: string;
  title: string;
  config: StormConfig;
  concurrencyChoices: number[];
  uplinkChoices: number[];
  runs: StormRun[];
  grouped: StormRun[];
  trace: SupportState[];
  notes: string[];
  sources: SourceLink[];
}

// DCI-349: GET /api/heldline (backend/app/heldline.py). Estimates.
export interface HeldLineWait {
  detectS: number;
  deadShare: number;
  meanWaitS: number;
  worstWaitS: number;
}

export interface HeldLineRow {
  keepaliveS: number;
  firewall: string;
  idleS: number;
  held: boolean;
  silent: HeldLineWait;
  reset: HeldLineWait;
}

export interface HeldLineFirewall {
  id: string;
  name: string;
  idleS: number;
  confirmed: boolean;
  resets: boolean;
  source: string;
  url: string;
}

export interface HeldLineResponse {
  rows: HeldLineRow[];
  chosen: HeldLineRow;
  keepalives: number[];
  firewalls: HeldLineFirewall[];
  detectS: number;
  reconnectS: number;
  polling: { heartbeatS: number; meanWaitS: number; worstWaitS: number };
  perConnection: string;
  notes: string[];
  sources: SourceLink[];
}
