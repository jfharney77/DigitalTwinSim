import type { Viz } from "@twinsim/twin-ui";
// Wire types for the S5232F-ON spine-layer visualizer. These mirror the pydantic models
// in backend/app/models.py, which serialize snake_case → camelCase.

export type RegionKind = "spine" | "leaf" | "server";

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

export interface OpenQuestion {
  title: string;
  detail: string;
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
  openQuestions: OpenQuestion[];
  sources: SourceLink[];
  overview: string;
  photo: Photo | null;
}

export type FabricPhase =
  | "off"
  | "cable"
  | "routes"
  | "serve"
  | "reload"
  | "rejoin"
  | "grow"
  | "fill"
  | "fail"
  | "steady";

// What one of the four spine positions is doing.
export type SpineState = "absent" | "dark" | "up" | "reloading" | "failed";

export interface FabricState {
  step: number;
  phase: FabricPhase;
  label: string;
  description: string;
  activeRegions: string[];
  spineStates: SpineState[];
  spines: number;
  spinesUp: number;
  linksPerLeafPerSpine: number;
  leaves: number;
  leafPairs: number;
  serverPorts: number;
  spinePortsUsed: number;
  spinePortsFree: number;
  linksUp: number;
  leafDownGbps: number;
  leafUplinkGbps: number;
  leafOversub: number;
  leafRatio: string;
  pathsPerServer: number;
  serverPortsCutOff: number;
  oneSpineServerPortsCutOff: number;
  spineWatts: number;
  elapsedSeconds: number;
  cycleCost: number;
}

export interface ForwardingFigure {
  bpps: number;
  printed: string;
  source: string;
  lineRateFrameBytes: number;
}

export interface DesignRow {
  spines: number;
  linksPerLeafPerSpine: number;
  leaves: number;
  leafPairs: number;
  serverPorts: number;
  oversub: number;
  uplinkGbpsOneDown: number;
  oversubOneDown: number;
  shareLostPct: number;
  typicalWatts: number;
}

export interface Arithmetic {
  spinePorts: number;
  portGbps: number;
  fibrePorts: number;
  fibreGbps: number;
  capacityGbps: number;
  portSumGbps: number;
  minFrameBpps: number;
  forwardingFigures: ForwardingFigure[];
  bufferMb: number;
  latencyNs: number;
  bufferShareEstimate: number;
  incastSenders: number;
  incastShareMs: number;
  incastWholeMs: number;
  leafServerPorts: number;
  leafServerGbps: number;
  leafUplinks: number;
  leafDownGbps: number;
  typicalWatts: number;
  maxWatts: number;
  powerProvenance: string;
  designs: DesignRow[];
  leafDesignNote: string;
}

export interface FabricResponse {
  trace: FabricState[];
  viz?: Viz | null;
  arithmetic: Arithmetic;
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
