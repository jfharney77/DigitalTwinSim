import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Precision 5 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "cpu"
  | "connector"
  | "memory"
  | "gpu"
  | "gpumemory"
  | "storage"
  | "power"
  | "cooling"
  | "battery"
  | "cover";

// How a part is held in the machine; the repair ledger reads this.
export type Attach = "soldered" | "module" | "separate";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface BoardRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  attach: Attach;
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

export interface LaptopAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: BoardRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type UpgradePhase =
  | "running"
  | "shutdown"
  | "open"
  | "remove"
  | "fit"
  | "close"
  | "train"
  | "boot"
  | "upgraded";

export interface RepairLedger {
  partId: string;
  partsRetired: string[];
  mainboardsReplaced: number;
}

export interface UpgradeState {
  step: number;
  phase: UpgradePhase;
  label: string;
  description: string;
  activeRegions: string[];
  installedMemoryGb: number;
  usableMemoryGb: number;
  // Pinned aliases in models.py (memorySpeedMtps, cfPartsRetired,
  // cfMainboardsReplaced).
  memorySpeedMtps: number;
  pagedToDiskGb: number;
  partsRetired: number;
  mainboardsReplaced: number;
  cfPartsRetired: number;
  cfMainboardsReplaced: number;
  powerWatts: number;
  elapsedMinutes: number;
  cycleCost: number;
}

export interface UpgradeResponse {
  trace: UpgradeState[];
  viz?: Viz | null;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  ledger: RepairLedger | null;
  solderedLedger: RepairLedger | null;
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

// Where a model of a given size runs on each module, and its ceiling
// (GET /api/fit, TI-020). The trace does not carry any of this.
export type FitVerdict = "gpu" | "system" | "pages";

export interface FitCell {
  memoryGb: number;
  where: FitVerdict;
  tokensPerSecond: number | null;
  estimate: boolean;
}

export interface FitRow {
  modelGb: number;
  sameSizeAsWorkingSet: boolean;
  cells: FitCell[];
}

export interface FitResponse {
  title: string;
  intro: string;
  note: string;
  memorySpeedMtps: number;
  busWidthBits: number;
  peakGbps: number;
  solderedPeerGbps: number;
  osReservedGb: number;
  ssdReadGbps: number;
  gpuGb: number;
  rows: FitRow[];
}

export interface SpeedPeer {
  label: string;
  capacity: string;
  mtps: number;
  peakGbPerS: number;
  isThisModule: boolean;
  modulePenaltyPercent: number;
}

export interface WorkloadRow {
  label: string;
  memoryShare: number;
  shareIsEstimate: boolean;
  timesLonger: number;
  rateLossPercent: number;
}

export interface PassRow {
  label: string;
  memoryGb: number;
  mtps: number;
  soldered: boolean;
  pagedGb: number;
  secondsBest: number;
  secondsLru: number;
  timesSlowerBest: number;
  timesSlowerLru: number;
  secondsOneFaultAtATime: number | null;
  estimate: boolean;
}

export interface MemSpeedResponse {
  title: string;
  intro: string;
  note: string;
  moduleMtps: number;
  busBits: number;
  workingSetGb: number;
  ssdFaultGbPerS: number;
  ssdFaultRateIsDefault: boolean;
  ssdOneFaultGbPerS: number;
  referencePassSeconds: number;
  peers: SpeedPeer[];
  workloads: WorkloadRow[];
  passes: PassRow[];
}
