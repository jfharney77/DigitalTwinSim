import type { Viz } from "@twinsim/twin-ui";
// Wire types for the XR8720t visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "timing"
  | "nic"
  | "ports"
  | "mgmt"
  | "cores"
  | "accelerator"
  | "memory"
  | "storage"
  | "cooling"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface SledRegion {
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

export interface SledAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: SledRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type CellSitePhase =
  | "off"
  | "power"
  | "boot"
  | "timing"
  | "fronthaul"
  | "layer1"
  | "onair"
  // Timing-loss scenarios only (DCI-144).
  | "ptp-lost"
  | "synce-lost"
  | "muted"
  | "restored";

export interface CellSiteState {
  step: number;
  phase: CellSitePhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  fanPercent: number;
  coresOnline: number;
  frequencyLocked: boolean;
  timingLocked: boolean;
  fronthaulLinksUp: number;
  phyRunning: boolean;
  // Illustrative count; Dell publishes no sectors-per-sled figure.
  sectorsOnAir: number;
  // Sectors transmitting with the clock unlocked. Exists to be zero.
  unsyncedSectors: number;
  // Fitted layer-1 accelerator cards. Exists to be zero.
  acceleratorCards: number;
  // Computed from site demand and sled capacity. Exists to be one.
  serversPerSite: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Timing-loss scenarios only (DCI-144); absent from the bring-up.
  timeErrorNs?: number;
  holdoverLeftS?: number;
  inHoldover?: boolean;
  oscillator?: string;
  // DCI-239: all radio links at full load, an estimate; absent until they are up.
  fronthaulPeakGbps?: number;
}

// The sum behind serversPerSite (backend/app/engine.py: site_arithmetic).
export interface SiteArithmetic {
  sectors: number;
  fronthaulPortsNeeded: number;
  transportPortsNeeded: number;
  portsNeeded: number;
  coresNeeded: number;
  sledPorts: number;
  sledCores: number;
  serversPerSite: number;
  previousPorts: number;
  previousCores: number;
  previousServersPerSite: number;
  hccCores: number;
  hccServersPerSite: number;
  note: string;
  // DCI-239: what one fronthaul port carries (backend/app/fronthaul.py).
  carrierMhz: number;
  streamsPerRadio: number;
  bfpBits: number;
  radioPeakGbps: number;
  portGbps: number;
  busiestPortPercent: number;
  fronthaulRows: {
    label: string;
    streams: number;
    cells: { bfpBits: number; gbps: number; portSharePercent: number; ports: number }[];
  }[];
  fronthaulNote: string;
  fronthaulSources: SourceLink[];
}

export interface CellSiteResponse {
  trace: CellSiteState[];
  // Present only when ?scenario= named a timing-loss trace.
  scenario?: string;
  viz?: Viz | null;
  arithmetic: SiteArithmetic | null;
  // Leveled landing prose for the bring-up page (backend/app/anatomy.py).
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

// GET /api/scenarios (backend/app/scenarios.py).
export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  oscillator?: string | null;
  sources: SourceLink[];
}

// TI-036: how far from its radios the sled may sit (backend/app/reach.py).
export interface PoolRow {
  sites: number;
  portsNeeded: number;
  coresNeeded: number;
  sleds: number;
  setBy: "ports" | "cores" | "both";
}

export interface ReachResponse {
  title: string;
  intro: string;
  caveat: string;
  poolingNote: string;
  usPerKm: number;
  budgets: { id: string; name: string; budgetUs: number; use: string }[];
  defaultBudget: string;
  usPerHop: number;
  hopChoices: number[];
  maxHops: number;
  radiosPerLink: number;
  reach: { budgetId: string; hops: number; usPerHop: number; maxKm: number }[];
  masts: { name: string; km: number }[];
  hubKm: number;
  lineKm: number;
  direct: PoolRow[];
  aggregated: PoolRow[];
  sources: { label: string; url: string }[];
}

// GET /api/cages (DCI-311, backend/app/cages.py): each cage's job and the
// transport links per step. Served beside the trace, never inside it.
export interface CagesResponse {
  cageJobs: Record<string, string[]>;
  sectors: number;
  transportLinksUp: Record<string, number[]>;
  orderIsIllustrative: boolean;
}
