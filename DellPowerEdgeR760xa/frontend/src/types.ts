import type { Viz } from "@twinsim/twin-ui";
// Wire types for the PowerEdge R760xa visualizer. These mirror the pydantic
// models in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind =
  | "gpu"
  | "storage"
  | "cooling"
  | "cpu"
  | "memory"
  | "power"
  | "expansion"
  | "management"
  | "board";

export interface ChassisRegion {
  id: string;
  kind: RegionKind;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
  description: string;
  // Optional depth for the isometric view, in map units.
  z?: number | null;
  height?: number | null;
}

export interface SourceLink {
  label: string;
  url: string;
}

export interface Stat {
  label: string;
  value: string;
}

export interface ChassisAnatomy {
  id: string;
  name: string;
  vendor: string;
  formFactor: string;
  generation: string;
  year: number;
  width: number;
  height: number;
  regions: ChassisRegion[];
  stats: Stat[];
  sources: SourceLink[];
  overview: string;
}

export type PowerPhase =
  | "racked"
  | "power"
  | "post"
  | "gpuinit"
  | "load"
  | "sustained"
  | "done";

export interface PowerOnState {
  step: number;
  phase: PowerPhase;
  label: string;
  description: string;
  activeRegions: string[];
  powerWatts: number;
  fanPercent: number;
  elapsedSeconds: number;
  cycleCost: number;
  gpuWatts: number[];
  frontGpuWatts: number;
  cpuWatts: [number, number];
  gpuZoneCfm: number;
  processorInletAboveRoomC: number;
  processorInletC: number;
  peerBytesCrossSocket: number;
  peerPairsTotal: number;
  peerPairsCrossSocket: number;
  peerPairsBridged: number;
  gpuBridge: boolean;
  psuRatingW: number;
  oneSupplyCovers: boolean;
}

export interface CardSlot {
  slot: number;
  riser: string;
  cpu: number;
  card: string;
  watts: number;
  front: boolean;
}

export interface BuildInfo {
  id: string;
  label: string;
  config: "dw" | "sw";
  bridge: boolean;
  card: string;
  cardWatts: number;
  cardWattsBasis: string;
  cpuTdpW: number;
  supply: string;
  psuRatingW: number;
  cards: CardSlot[];
}

export interface ClassLimit {
  classId: string;
  verdict: string;
  part: string;
  note: string;
  table: string;
  limitC: number | null;
}

export interface BuildLimit {
  buildId: string;
  label: string;
  ceilingC: number | null;
  ceilingClass: string;
  bindingPart: string;
  bindingNote: string;
  bindingTable: string;
  classes: ClassLimit[];
}

export interface LimitsResponse {
  altitudeM: number;
  cpuTdpW: number;
  dimm: string;
  source: string;
  rows: BuildLimit[];
  notes: string[];
}

export interface PowerOnResponse {
  intro: string;
  trace: PowerOnState[];
  // Optional drawing declarations (backend/app/viz.py).
  viz?: Viz | null;
  build: BuildInfo;
  flowSensitivity: { cfm: number; riseC: number }[];
  assumptions: string[];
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
  buildId: string;
}

export interface ExchangeHop {
  fromSlot: number;
  toSlot: number;
  link: "bridge" | "pcie";
  crossesSockets: boolean;
  rateGbPerS: number;
  gb: number;
  seconds: number;
  slowest: boolean;
}

export interface ExchangeAlgorithm {
  id: "ring" | "pair-first";
  label: string;
  seconds: number;
  hops: ExchangeHop[];
}

export interface ExchangeResponse {
  buildId: string;
  gb: number;
  bridge: boolean;
  cards: { slot: number; cpu: number }[];
  pcieLink: string;
  pcieGbPerS: number;
  bridgeGbPerS: number;
  explain: string;
  algorithms: ExchangeAlgorithm[];
  compare: { algorithm: ExchangeAlgorithm["id"]; bridge: boolean; seconds: number }[];
  assumptions: string[];
}
