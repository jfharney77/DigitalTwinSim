import type { Viz } from "@twinsim/twin-ui";
// Wire types for the MetadataIQ visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "namespace"
  | "snapshot"
  | "changelist"
  | "transfer"
  | "boundary"
  | "index"
  | "dashboard"
  | "client"
  | "ghost";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface IndexRegion {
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

// One directed hop on the map: metadata flows along "export" hops, a
// question travels along "ask" hops.
export interface PathLink {
  a: string;
  b: string;
  kind: "export" | "ask";
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface IndexAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: IndexRegion[];
  links: PathLink[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type IndexPhase =
  | "unindexed"
  | "configure"
  | "snapshot"
  | "baseline"
  | "cycle"
  | "drift"
  | "query"
  | "answer"
  | "steady"
  // Index-lost scenarios only (backend/app/indexhost.py, DCI-245).
  | "whole"
  | "host-lost"
  | "fallback"
  | "recover"
  | "back"
  | "caught-up"
  // The bulk permission change only (backend/app/cadence.py, DCI-328).
  | "burst"
  | "long-cycle"
  | "others-land"
  | "skipped"
  | "stale"
  | "landed"
  | "catch-up"
  | "recovered";

export interface IndexState {
  step: number;
  phase: IndexPhase;
  // Complete copies of the index; index-lost scenarios only.
  indexCopies?: number;
  // The bulk permission change only: distinct entries that differ from the
  // index, ticks that found the export job busy, and each cluster's part.
  uniqueChangesNotInIndexK?: number;
  skippedTicks?: number;
  parts?: ClusterPart[];
  label: string;
  description: string;
  activeRegions: string[];
  clustersIndexed: number;
  entriesOnClustersK: number;
  docsInIndexK: number;
  changelistEntriesK: number;
  batchesSent: number;
  snapshotsHeld: number;
  clusterFullPasses: number;
  // null while no index exists; never 0 once one does.
  indexAgeMinutes: number | null;
  changesNotInIndexK: number;
  // The hero counter: it exists to be 0.
  directoriesWalkedByQuery: number;
  treeWalkAvoidedDirsK: number;
  docsMatchedK: number;
  queryMs: number;
  elapsedMinutes: number;
  cycleCost: number;
}

// One cluster's line in the ledger the trace is computed from.
export interface ClusterLedger {
  id: string;
  name: string;
  site: string;
  workload: string;
  path: string;
  namespaceRegionId: string;
  filesK: number;
  dirsK: number;
  entriesK: number;
  baselineMinutes: number;
  baselineBatches: number;
  changesPerMinuteK: number;
}

export interface IndexResponse {
  trace: IndexState[];
  viz?: Viz | null;
  clusters: ClusterLedger[];
  question: string;
  schedule: string;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // Present only on an index-lost scenario.
  scenario?: ScenarioInfo;
  indexHost?: HostRisk;
  // Present only on the bulk permission change.
  cadence?: CadencePlan;
}

// One cluster's part of the index at one step of the bulk permission change.
export interface ClusterPart {
  id: string;
  name: string;
  ageMinutes: number;
  rateTimesAgeK: number;
  uniqueK: number;
  busy: boolean;
  skippedTicks: number;
}

// GET/POST /api/cadence: the export-cadence planner. Minutes are fractions.
export interface CadenceInputs {
  period: number;
  beta: number;
  w: number;
}

export interface CadenceCluster {
  id: string;
  name: string;
  changesPerMinuteK: number;
  hotShare: number;
  hotEntriesK: number;
  uniqueK: number;
  uniqueRatio: number;
  cycleMinutes: number;
  meanAgeMinutes: number;
  worstAgeMinutes: number;
  jobShare: number;
  minPeriodMinutes: number;
  bestPeriodMinutes: number;
}

export interface CadencePeriodRow {
  period: number;
  cycleLow: number;
  cycleHigh: number;
  meanAgeLow: number;
  meanAgeHigh: number;
  worstAgeLow: number;
  worstAgeHigh: number;
  jobShareLow: number;
  jobShareHigh: number;
}

export type Alignment = "aligned" | "independent" | "staggered";

export interface FleetAge {
  id: Alignment;
  label: string;
  meanAgeMinutes: number;
  worstAgeMinutes: number;
  youngestAgeMinutes: number;
  note: string;
}

export interface HostLoad {
  arrivingK: number;
  ingestKPerMinute: number;
  minutes: number;
  ratio: number;
  threshold: number;
  align: boolean;
}

export interface BurstOutcome {
  rule: "skip" | "queue";
  label: string;
  changelistK: number;
  cycleMinutes: number;
  landsAt: number;
  worstAgeMinutes: number;
  ticksMissed: number[];
  recoveredAt: number;
}

export interface CadencePlan {
  inputs: CadenceInputs;
  clusters: CadenceCluster[];
  periodRows: CadencePeriodRow[];
  floorMinutes: number;
  weightClosedFormMinutes: number;
  fleet: FleetAge[];
  host: HostLoad;
  burst: BurstOutcome[];
  burstEntriesK: number;
  burstMissingK: number;
  burstRateTimesAgeK: number;
  burstTimesTooLow: number;
  intro: string;
  floorNote: string;
  fleetNote: string;
  burstNote: string;
  estimateNote: string;
  assumptions: { name: string; value: string; basis: string }[];
}

export interface ScenarioInfo {
  id: string;
  name: string;
  summary: string;
  heroMetric: string;
  basis: string;
}

export interface HostRiskRow {
  id: string;
  label: string;
  unit: "bytes" | "count" | "minutes";
  low: number;
  used: number;
  high: number;
  basis: string;
}

export interface HostRisk {
  documents: number;
  bytesPerDocumentLow: number;
  bytesPerDocumentUsed: number;
  bytesPerDocumentHigh: number;
  rows: HostRiskRow[];
  note: string;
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
  anatomy: IndexAnatomy;
  litWith: Record<string, string[]>;
}

// GET/POST /api/sizing: the index sizing planner. Byte counts are bytes.
export interface SizingInputs {
  documents: number;
  bytesPerDocument: number;
  replicas: number;
  targetShardGb: number;
  headroomPercent: number;
}

export interface ShardLayout {
  label: string;
  shards: number;
  documentsPerShard: number;
  bytesPerShard: number;
  overDocumentGuide: boolean;
  overTargetSize: boolean;
}

export interface SizingRange {
  bytesPerDocument: number;
  primaryBytes: number;
  totalDiskBytes: number;
  primaryShards: number;
}

export interface SizingPlan {
  inputs: SizingInputs;
  primaryBytes: number;
  totalDiskBytes: number;
  primaryShards: number;
  shardsForDocumentGuide: number;
  documentGuidePerShard: number;
  layouts: ShardLayout[];
  ranges: SizingRange[];
  dataNodesMin: number;
  diskPerNodeBytes: number;
  shardDocumentCap: number;
  singleShardCapPercent: number;
  paperDiskBytes: number;
  paperDiskBytesPerDocument: number;
  rebuildMinutes: number;
  intro: string;
  estimateNote: string;
  capNote: string;
  guideNote: string;
  hostsNote: string;
  rebuildNote: string;
  assumptions: { name: string; value: string; basis: string }[];
}
