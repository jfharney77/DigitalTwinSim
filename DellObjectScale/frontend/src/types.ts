import type { Viz } from "@twinsim/twin-ui";
// Wire types for the ObjectScale visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "client"
  | "api"
  | "router"
  | "namespace"
  | "erasure"
  | "datanode"
  | "search"
  | "management"
  | "ghost";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface ObjectRegion {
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

// One directed hop on the map: a request comes in along "request" hops and
// continues along its own kind.
export type LinkKind = "request" | "name" | "data" | "list" | "search";

export interface PathLink {
  a: string;
  b: string;
  kind: LinkKind;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface ObjectAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ObjectRegion[];
  links: PathLink[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type ObjectPhase =
  | "idle"
  | "put"
  | "shard"
  | "index"
  | "encode"
  | "grow"
  | "list"
  | "search"
  | "rebalance"
  | "get"
  | "get-wide";

// Where the trace's first chunk sits on one step (DCI-121). Node numbers are
// 1-based; the engine derives all of it from its one placement function.
export interface SampleChunk {
  // Nodes holding a whole copy while the chunk is open; [] once sealed.
  mirrorNodes: number[];
  // Node of each of the sixteen fragments, data first; [] until sealed.
  fragmentNodes: number[];
  // On the rebalance step only: the fragments that changed node (numbered
  // from 1) and the node each one left.
  movedFragments: number[];
  movedFrom: number[];
}

export interface ObjectState {
  step: number;
  phase: ObjectPhase;
  label: string;
  description: string;
  activeRegions: string[];
  objects: number;
  // The hero counter: it exists to be 1.
  namespaceDepth: number;
  // And this one exists to be 0.
  directories: number;
  lookupsPerKey: number;
  treeLookupsPerKey: number;
  // null on steps that resolve no key.
  partition: number | null;
  nodes: number;
  chunksSealed: number;
  fragmentsStored: number;
  mirrorCopies: number;
  fragmentLossesTolerated: number;
  nodeLossesTolerated: number;
  logicalTb: number;
  rawTb: number;
  listRequests: number;
  keysEnumerated: number;
  listSeconds: number;
  searchRequests: number;
  keysReturned: number;
  searchMs: number;
  fragmentsMoved: number;
  keysChanged: number;
  sampleChunk: SampleChunk;
  // The rebalance as a job (DCI-124): 0 or "" until the rebalance step.
  // Hours are at an illustrative rate; Dell publishes none.
  movedTb: number;
  rebalanceHours: number;
  rebalanceOrder: string;
  exposureHours: number;
  elapsedSeconds: number;
  cycleCost: number;
  // The read on the two GET steps (DCI-138); absent on every other step.
  read?: ReadStat;
}

// DCI-138: one GET's read. Times in units of one fragment's mean service
// time (an estimate); slowNode is 0 when no slow node is involved.
export interface ReadStat {
  fragmentsTouched: number;
  fragmentsNeeded: number;
  fragmentsIssued: number;
  readP99Ts: number;
  readP99PlainTs: number;
  nodeLoad: number;
  hedgeChoice: string;
  slowNode: number;
}

export interface ReadOption {
  id: string;
  kind: "plain" | "eager" | "delayed";
  extra: number;
  issued: number;
  load: number;
  stable: boolean;
  p99: number | null;
}

export interface ReadPlan {
  width: number;
  load: number;
  slow: string;
  choice: string;
  p99: number;
  plainP99: number;
  options: ReadOption[];
}

// GET /api/readtail: the panel's grid of plans for a 12-wide read.
export interface ReadTailResponse {
  tSMs: Record<string, number>;
  tSEstimated: boolean;
  quantile: number;
  slowFactor: number;
  slowShare: number;
  traceLoad: number;
  slowNode: number;
  plans: ReadPlan[];
  frame: ReadPlan;
  note: string;
}

// One sample key: one lookup in the flat table whatever it looks like.
export interface KeyRow {
  key: string;
  slashes: number;
  partition: number;
  flatLookups: number;
  treeLookups: number;
}

// One order the rebalance could move fragments in (DCI-124).
export interface RebalanceOrderRow {
  id: string;
  label: string;
  // Mean share of the move a chunk spends at the lower tolerance.
  exposureFraction: number;
  exposureHours: number;
  firstProtectedHours: number;
  // Share of chunks at the higher tolerance when i/16 of the move is done.
  protected: number[];
}

export interface RebalancePlan {
  movedTb: number;
  perNodeTb: number;
  oldNodes: number;
  newNodes: number;
  mbSPerNode: number;
  rateEstimated: boolean;
  rateNote: string;
  hours: number;
  toleranceDuring: number;
  toleranceAfter: number;
  order: string;
  orders: RebalanceOrderRow[];
  note: string;
}

export interface ReclaimRow {
  fraction: number;
  pattern: string;
  threshold: number;
  mergeAtDead: number;
  emptyShare: number;
  eligibleShare: number;
  emptyChunks: number;
  mergedChunks: number;
  deletedRawTb: number;
  rawFreedTb: number;
  stuckRawTb: number;
  rawHeldTb: number;
  copiedTb: number;
  copyHours: number;
  typicalDead: number;
}

export interface ReclaimResponse {
  objectsPerChunk: number;
  chunks: number;
  rawTb: number;
  nodes: number;
  mbSPerNode: number;
  rateNote: string;
  defaultThreshold: number;
  thresholds: { value: number; label: string; mergeAtDead: number }[];
  rows: ReclaimRow[];
  note: string;
}

export interface ObjectResponse {
  trace: ObjectState[];
  viz?: Viz | null;
  keys: KeyRow[];
  rebalance?: RebalancePlan | null;
  key: string;
  question: string;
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

// GET /api/counterfactual: the other machine as a map, for the side-by-side
// view. Same regions in the same places, roles swapped.
export interface Counterfactual {
  baseTitle: string;
  title: string;
  note: string;
  captions: string[];
  anatomy: ObjectAnatomy;
  litWith: Record<string, string[]>;
}
