import type { FlowPathData, Viz } from "@twinsim/twin-ui";
// Wire types for the ED-DCX7 visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "host"
  | "storage"
  | "portblade"
  | "core"
  | "control"
  | "service"
  | "manager"
  | "chassis";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface FabricRegion {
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

export interface FabricAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: FabricRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
  // Where I/O travels on the map (backend twinkit.flow).
  flowPaths?: FlowPathData[];
}

export type FabricPhase =
  | "off"
  | "boot"
  | "link"
  | "flogi"
  | "nameserver"
  | "zoning"
  | "plogi"
  | "io"
  | "probe"
  | "slowdrain"
  | "quarantine"
  | "steady";

export interface FabricState {
  step: number;
  phase: FabricPhase;
  label: string;
  description: string;
  activeRegions: string[];
  devicesLoggedIn: number;
  namesRegistered: number;
  zonesActive: number;
  portLogins: number;
  // Illustrative Gb/s per zoned pair, keyed "host-h1>stor-s1".
  flowGbps: Record<string, number>;
  ioGbps: number;
  framesOutsideZone: number;
  framesDiscardedByZoning: number;
  framesSentWithoutCredit: number;
  victimStallMicrosPerSec: number;
  // [source, destination] of an attempt the fabric refused at this step.
  blockedPath: string[];
  stalledRegions: string[];
  elapsedSeconds: number;
  cycleCost: number;
}

export interface Zone {
  name: string;
  members: string[];
}

export interface FabricResponse {
  trace: FabricState[];
  zones: Zone[];
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Optional drawing declarations (backend/app/viz.py).
  viz?: Viz | null;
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

// --- slow drain from credits (GET /api/slowdrain; backend app/slowdrain.py) ---

export interface CreditFabricState extends FabricState {
  txCreditZeroPct: Record<string, number>;
  txCreditZeroTicksPerSec: Record<string, number>;
  flowsBelowDemand: string[];
  remedy: string;
  framesDiscardedHoldTime: number;
}

export interface SlowDrainModel {
  model: string;
  scenario: string;
  lineGbps: number;
  credits: number;
  holdTimeMs: number;
  zeroCreditTickUs: number;
  drainGbps: number;
  interleave: string;
  notes: string[];
}

export interface SlowDrainResponse {
  trace: CreditFabricState[];
  model: SlowDrainModel;
}

// The zoning planner (TI-056): GET /api/zoning.
export interface ZoningRow {
  style: string;
  name: string;
  zoneCount: number;
  allowedPairs: number;
  hostHostPairs: number;
  hostPort: string;
  hostFlapRecipients: number;
  targetPort: string;
  targetFlapRecipients: number;
}

export interface ZoningPlanResponse {
  style: string;
  name: string;
  hosts: number;
  targets: number;
  zoneCount: number;
  firstZone: { name: string; members: string[]; principal: string | null };
  pairs: { total: number; hostTarget: number; hostHost: number; targetTarget: number };
  recipients: Record<string, string[]>;
  probeAllowed: boolean;
  explanation: string;
  notes: string[];
  comparison: ZoningRow[];
}

// The login ladder (DCI-321): GET /api/rungs.
export interface DeviceRung {
  device: string;
  kind: "host" | "storage";
  rung: number; // 0 none, 1 address, 2 registered, 3 zoned, 4 session
  fcid: string | null;
  sees: string[];
  refused: string[];
  sessions: number;
}

export interface RungStep {
  phase: FabricPhase;
  devices: DeviceRung[];
}

export interface RungsResponse {
  rungNames: string[];
  phases: RungStep[];
  addressNote: string;
}

// The boot storm by zoning style (DCI-324): GET /api/rscn.
export interface RscnLoad {
  style: string;
  name: string;
  zones: number;
  rscnBoot: number;
  entriesBoot: number;
  queriesBoot: number;
  rscnPerBounce: number;
  rscnPerArrayBounce: number;
  drainSeconds: number;
}

export interface RscnModel {
  hosts: number;
  arrayPorts: number;
  targetsPerHost: number;
  ports: number;
  chassisPorts: number;
  nsQueriesPerSec: number;
  nsQueriesPerSecIsEstimate: boolean;
  rows: RscnLoad[];
  lead: string;
  notes: string[];
}
