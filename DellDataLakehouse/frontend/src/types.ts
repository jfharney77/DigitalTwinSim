import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Data Lakehouse visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "client"
  | "coordinator"
  | "catalog"
  | "worker"
  | "ghost"
  | "network"
  | "lake"
  | "objectstore"
  | "database"
  | "files";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface LakehouseRegion {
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

export interface LakehouseAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: LakehouseRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type QueryPhase =
  | "idle"
  | "parse"
  | "plan"
  | "pushdown"
  | "scan"
  | "join"
  | "result"
  | "done";

export interface QueryState {
  step: number;
  phase: QueryPhase;
  label: string;
  description: string;
  activeRegions: string[];
  rowsInScopeM: number;
  rowsLeftAtSourceM: number;
  rowsMovedToEngineM: number;
  movedToEngineGb: number;
  rowsDiscardedAtEngineM: number;
  rowsJoinedM: number;
  resultRows: number;
  sourcesWithPushdown: number;
  splitsPlanned: number;
  splitsDone: number;
  workersScanning: number;
  // The hero counter: it exists to be 0.
  copiedToWarehouseGb: number;
  warehouseCopyAvoidedGb: number;
  elapsedMs: number;
  cycleCost: number;
}

// One source's line in the ledger the trace is computed from.
export interface SourceLedger {
  id: string;
  name: string;
  system: string;
  regionId: string;
  rowsM: number;
  atRestGb: number;
  pushdown: boolean;
  mechanism: string;
  rowsLeftM: number;
  rowsMovedM: number;
  movedGb: number;
  rowsKeptByEngineM: number;
}

export interface QueryResponse {
  trace: QueryState[];
  viz?: Viz | null;
  ledger: SourceLedger[];
  sql: string;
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

// GET /api/counterfactual: the other design as a map, for the side-by-side
// view. Same regions in the same places, roles swapped.
export interface Counterfactual {
  baseTitle: string;
  title: string;
  note: string;
  captions: string[];
  anatomy: LakehouseAnatomy;
  litWith: Record<string, string[]>;
}

// DCI-185: GET /api/compaction.
export interface CompactionRow {
  intervalH: number;
  costPerHourS: number;
  peakFiles: number;
  meanExtraS: number;
  isOptimum: boolean;
}

export interface CompactionResponse {
  filesPerH: number;
  hotShare: number;
  compactionCostS: number;
  intervalH: number;
  costPerHourS: number;
  peakFiles: number;
  meanExtraS: number;
  optimumH: number;
  optimumCostPerHourS: number;
  maxExtraS: number;
  latencyCapH: number;
  withinCap: boolean;
  rows: CompactionRow[];
  curve: { intervalH: number; costPerHourS: number }[];
  sawtoothStepMin: number;
  sawtooth: number[];
  ledgerNote: string;
  note: string;
  sources: { label: string; url: string }[];
}

export type JoinPlan = "partitioned" | "broadcast";

export interface JoinExchange {
  id: "customers" | "returns";
  title: string;
  probeLabel: string;
  probeRowsM: number;
  probeBytesPerRow: number;
  probeGb: number;
  buildLabel: string;
  buildRowsM: number;
  buildBytesPerRow: number;
  buildGb: number;
  options: { plan: JoinPlan; sentGb: number; memoryPerWorkerGb: number; fits: boolean }[];
  requested: JoinPlan;
  used: JoinPlan;
  refused: boolean;
  overBroadcastCap: boolean;
}

export interface ExchangeResponse {
  workers: number;
  memoryLimitGb: number;
  heapGb: number;
  broadcastCapGb: number;
  joins: JoinExchange[];
  movedFromSourcesGb: number;
  movedBetweenWorkersGb: number;
  fits: boolean;
  projectionNote: string;
  note: string;
  sources: { label: string; url: string }[];
}
