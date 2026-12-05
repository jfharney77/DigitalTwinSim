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
  | "get";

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
  elapsedSeconds: number;
  cycleCost: number;
}

// One sample key: one lookup in the flat table whatever it looks like.
export interface KeyRow {
  key: string;
  slashes: number;
  partition: number;
  flatLookups: number;
  treeLookups: number;
}

export interface ObjectResponse {
  trace: ObjectState[];
  viz?: Viz | null;
  keys: KeyRow[];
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
