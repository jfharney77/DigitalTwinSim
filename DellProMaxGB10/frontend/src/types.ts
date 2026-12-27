import type { Viz } from "@twinsim/twin-ui";
// Wire types for the Pro Max with GB10 visualizer. These mirror the pydantic models in
// backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "memory"
  | "cpu"
  | "gpu"
  | "storage"
  | "nic"
  | "cable"
  | "power";

export interface Photo {
  url: string;
  caption: string;
  credit: string;
}

export interface UnitRegion {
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

export interface PairAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: UnitRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type PairPhase =
  | "off"
  | "power"
  | "boot"
  | "fits"
  | "single"
  | "refused"
  | "cable"
  | "linktrain"
  | "split"
  | "prefill"
  | "decode"
  | "steady"
  // The peer-lost scenario only.
  | "peerlost"
  | "failed"
  | "rejoin"
  | "retrain"
  | "reload"
  | "recovered"
  | "fallback";

export interface PairState {
  step: number;
  phase: PairPhase;
  label: string;
  description: string;
  activeRegions: string[];
  unitsPowered: number;
  // Exists to be zero: nothing but the cable joins the two units.
  switchesBetweenUnits: number;
  linkUp: boolean;
  memoryPoolGb: number;
  addressSpaces: number;
  requestedModelGb: number;
  loadRefused: boolean;
  weightsFirstGb: number;
  weightsSecondGb: number;
  storageReadGb: number;
  cableTransferredGb: number;
  cableKbPerToken: number;
  cableGbps: number;
  tokensPerSecond: number;
  powerWatts: number;
  elapsedSeconds: number;
  cycleCost: number;
  // Present only on the peer-lost scenario's steps (backend PeerState).
  outageSeconds?: number;
  tokensLost?: number;
  unitsAbleToServe?: number;
  partialModelGb?: number;
}

export interface TokenSegment {
  who: "a" | "b" | "cable";
  ms: number;
}

export interface TokenStrip {
  modelGb: number;
  readGbPerUnit: number[];
  segments: TokenSegment[];
  tokenMs: number;
  tokensPerSecond: number;
}

export interface TokenSegments {
  single: TokenStrip;
  pair: TokenStrip;
  unitMemoryGb: number;
  reserveGbPerUnit: number;
}

export interface PairResponse {
  trace: PairState[];
  viz?: Viz | null;
  // Leveled landing prose for the trace page (backend/app/anatomy.py).
  introTitle: string;
  intro: string;
  // One token's time on one box and on the pair (DCI-266); the pairing trace
  // only.
  tokenSegments?: TokenSegments | null;
  // The peer-lost scenario only.
  scenario?: string;
  assumptions?: string[];
}

export interface ScenarioInfo {
  id: string;
  title: string;
  summary: string;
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

// DCI-145: GET /api/split, the split-choice comparison (opt-in; the trace
// is unchanged).
export interface SplitRow {
  id: string;
  label: string;
  splitMode: "layer" | "tensor";
  streams: number;
  crossingUs: number;
  crossingsPerToken: number;
  memoryMs: number;
  crossingMs: number;
  msPerToken: number;
  tokensPerSecond: number;
  aggregateTokensPerSecond: number;
}

export interface SplitSweepPoint {
  crossingUs: number;
  tensorTokensPerSecond: number;
}

export interface SplitChoiceResponse {
  id: string;
  title: string;
  layers: number;
  layersIsEstimate: boolean;
  tensorCrossingUs: number;
  breakEvenUs: number;
  layerTokensPerSecond: number;
  rows: SplitRow[];
  sweep: SplitSweepPoint[];
  summary: string;
}
